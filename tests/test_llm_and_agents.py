"""Cache, rejeu, borne multi-agents, contexte et non-fuite."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from testmender.benchmark.materialize import Workspace
from testmender.context import ContextOptions, build_context
from testmender.llm.client import (
    CachedClient,
    CacheMiss,
    FakeLlmClient,
    ReplayClient,
    cache_key,
)
from testmender.llm.journal import Journal
from testmender.models import (
    Case,
    ExecStatus,
    LlmOptions,
    Message,
    RunConfig,
    Strategy,
    TestExecution,
)
from testmender.pipeline import build_jobs
from testmender.repair.multi_agent import MultiAgentStrategy


def _options(seed: int = 42) -> LlmOptions:
    return LlmOptions(temperature=0, seed=seed, num_ctx=8192)


def test_cache_key_is_stable_and_changes_with_seed() -> None:
    messages = [Message(role="user", content="bonjour")]
    schema = {"type": "object"}
    first = cache_key("m", _options(), schema, messages)
    second = cache_key("m", _options(), schema, messages)
    third = cache_key("m", _options(43), schema, messages)
    assert first == second
    assert first != third


def test_replay_miss_and_cache_hit(tmp_path: Path) -> None:
    def clock() -> datetime:
        return datetime(2026, 12, 6, tzinfo=timezone.utc)

    fake = FakeLlmClient(lambda *_args: '{"verdict":"UNSURE","confidence":0,"rationale":"x","edits":[]}')
    cached = CachedClient(fake, tmp_path, clock)
    messages = [Message(role="user", content="cas")]
    schema = {"type": "object"}
    first = cached.chat(messages, schema, _options(), "m")
    assert first.cache_hit is False
    second = cached.chat(messages, schema, _options(), "m")
    assert second.cache_hit is True
    assert second.content == first.content
    replay = ReplayClient(tmp_path)
    assert replay.contains(messages, schema, _options(), "m")
    try:
        replay.chat(messages, schema, _options(99), "m")
        raise AssertionError("cache manquant")
    except CacheMiss as exc:
        assert exc.keys


def _context():
    from testmender.context import RepairContext

    return RepairContext(
        case_id="C01",
        commit_message="ajuste le calcul",
        include_commit_message=True,
        diff="diff --git a/src/main/java/A.java",
        test_source="// src/test/java/A.java\nvoid checks(){ assertEquals(1, a); }",
        failure_message="expected: <1> but was: <2>",
        failure_kind="ASSERTION",
        trace="line",
        signatures="public int a();",
        tokens_estimated=20,
        sha256="abc",
        variant="ma/v1",
        attempt_key="R-20261206-120000-abcdef/C01/MULTI_AGENT/m/ma/v1/1/0",
    )


def test_multi_agent_stops_at_seven_calls_when_critic_revises(tmp_path: Path) -> None:
    def handler(messages, _schema, _options, _model):
        system = messages[0].content
        if "réparateur" in system:
            return json.dumps(
                {
                    "rationale": "correctif",
                    "edits": [{"path": "src/main/java/A.java", "search": "a", "replace": "b"}],
                }
            )
        if "diagnostiqueur" in system:
            return json.dumps({"verdict": "REAL_BUG", "confidence": 0.6, "rationale": "écart"})
        return json.dumps({"decision": "REVISE", "reasons": ["trop large"], "suspected_masking": True})

    journal = Journal(tmp_path / "prompts.jsonl", lambda: datetime(2026, 12, 6, tzinfo=timezone.utc))
    strategy = MultiAgentStrategy(
        FakeLlmClient(handler),
        journal,
        Path(__file__).resolve().parents[1],
        _options(),
        "qwen",
        max_retries=2,
    )
    context = _context()
    result = strategy.propose(context)
    assert result.agent_trace is not None
    assert result.agent_trace.agent_calls <= 7
    assert result.agent_trace.critic_rejected is True
    assert result.proposal is not None
    assert result.proposal.verdict.value == "UNSURE"
    assert journal.count == result.agent_trace.agent_calls


def test_diagnoser_is_rerun_only_once(tmp_path: Path) -> None:
    calls = {"diag": 0}

    def handler(messages, _schema, _options, _model):
        system = messages[0].content
        if "réparateur" in system:
            return json.dumps(
                {
                    "rationale": "test",
                    "edits": [{"path": "src/test/java/A.java", "search": "a", "replace": "b"}],
                }
            )
        if "diagnostiqueur" in system:
            calls["diag"] += 1
            return json.dumps({"verdict": "OBSOLETE_TEST", "confidence": 0.4, "rationale": "test"})
        if "réparateur" in system:
            return json.dumps(
                {
                    "rationale": "test",
                    "edits": [{"path": "src/test/java/A.java", "search": "a", "replace": "b"}],
                }
            )
        return json.dumps({"decision": "REJECT_VERDICT", "reasons": ["mauvais sens"], "suspected_masking": False})

    journal = Journal(tmp_path / "prompts.jsonl", lambda: datetime(2026, 12, 6, tzinfo=timezone.utc))
    root = Path(__file__).resolve().parents[1]
    strategy = MultiAgentStrategy(FakeLlmClient(handler), journal, root, _options(), "qwen", 2)
    result = strategy.propose(_context())
    assert calls["diag"] == 2
    assert result.agent_trace is not None
    assert result.agent_trace.diagnoser_reruns == 1
    assert result.agent_trace.critic_rejected is True


def test_full_config_has_four_llm_arms() -> None:
    config = RunConfig.model_validate(
        {
            "models": ["m"],
            "variants": ["zs/v1", "fs/v1", "cot/v1"],
            "strategies": ["LLM", "BASELINE"],
            "reps": 3,
            "include_commit_message": [True, False],
        }
    )
    jobs = build_jobs(config, ["C01"])
    llm = [job for job in jobs if job.strategy is Strategy.LLM]
    flags = {(job.variant, job.include_commit_message) for job in llm}
    assert flags == {("zs/v1", True), ("fs/v1", True), ("fs/v1", False), ("cot/v1", True)}
    assert len(llm) == 12
    assert len([job for job in jobs if job.strategy is Strategy.BASELINE]) == 3


def test_context_truncates_under_budget(tmp_path: Path) -> None:
    (tmp_path / "src" / "main" / "java").mkdir(parents=True)
    (tmp_path / "src" / "test" / "java" / "com").mkdir(parents=True)
    source = tmp_path / "src" / "main" / "java" / "Big.java"
    source.write_text("public class Big {\n" + ("    public int value = 1;\n" * 400) + "}\n", encoding="utf-8")
    test = tmp_path / "src" / "test" / "java" / "com" / "BigTest.java"
    test.write_text("class BigTest { void checks() { assertEquals(1, 2); } }\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@localhost"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-m", "before"], cwd=tmp_path, check=True, capture_output=True)
    before = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True, check=True
    ).stdout.strip()
    source.write_text(source.read_text(encoding="utf-8").replace("value = 1", "value = 2"), encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-m", "after"], cwd=tmp_path, check=True, capture_output=True)
    after = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True, check=True
    ).stdout.strip()
    execution = TestExecution(
        status=ExecStatus.FAIL,
        tests_run=1,
        failures=[
            {
                "test": "com.BigTest#checks",
                "kind": "ASSERTION",
                "message": "expected: <1> but was: <2>",
                "trace": ["ligne " + ("x" * 80)] * 30,
            }
        ],
        duration_ms=5,
    )
    context = build_context(
        Case(id="C01", title="Grand fichier", commit_message="ajuste une valeur"),
        Workspace(tmp_path, before, after),
        execution,
        ContextOptions(budget_tokens=30, include_commit_message=True),
    )
    assert context.truncations
    assert context.tokens_estimated <= 80


def test_no_groundtruth_import_in_sealed_modules() -> None:
    root = Path(__file__).parents[1] / "src" / "testmender"
    sealed = [
        "context.py",
        "llm/client.py",
        "llm/templates.py",
        "llm/journal.py",
        "repair/apply.py",
        "repair/baseline.py",
        "repair/llm_strategy.py",
        "repair/multi_agent.py",
    ]
    for relative in sealed:
        assert "groundtruth" not in (root / relative).read_text(encoding="utf-8")
