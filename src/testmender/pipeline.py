"""Orchestration : un fil LLM, validations Maven en parallèle, reprise par attempt_key."""

from __future__ import annotations

import platform
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from testmender.benchmark.materialize import Workspace, materialize
from testmender.benchmark.public import list_case_ids, load_public
from testmender.context import ContextOptions, build_context
from testmender.llm.client import CacheMiss, LlmUnavailable, ReplayClient
from testmender.llm.journal import Journal
from testmender.models import (
    AgentTrace,
    Attempt,
    AttemptStatus,
    ContextInfo,
    Draft,
    Flag,
    LlmOptions,
    Outcome,
    Proposal,
    Run,
    RunConfig,
    RunStatus,
    Strategy,
    TestExecution,
    Verdict,
)
from testmender.oracle import OracleOptions, evaluate
from testmender.repair.apply import apply
from testmender.repair.baseline import NaiveBaselineStrategy
from testmender.repair.llm_strategy import LlmStrategy, StrategyResult
from testmender.repair.multi_agent import MultiAgentStrategy
from testmender.runner import run_tests
from testmender.store import append_jsonl, read_jsonl, write_json_atomic

_FORBIDDEN = re.compile(r'[<>:"/\\|?*]')


def safe_dirname(key: str) -> str:
    """Nom de dossier valide sous Windows : `:` (nom de modèle Ollama), `/`, etc. remplacés par `_`."""
    return _FORBIDDEN.sub("_", key)


@dataclass
class Job:
    case_id: str
    strategy: Strategy
    model: str | None
    variant: str | None
    include_commit_message: bool
    rep: int

    def key(self, run_id: str) -> str:
        model = self.model or "-"
        variant = self.variant or "-"
        flag = "1" if self.include_commit_message else "0"
        return f"{run_id}/{self.case_id}/{self.strategy.value}/{model}/{variant}/{flag}/{self.rep}"


def build_jobs(config: RunConfig, case_ids: list[str]) -> list[Job]:
    flags = list(config.include_commit_message) or [True]
    jobs: list[Job] = []
    for case_id in case_ids:
        for rep in range(config.reps):
            if Strategy.LLM in config.strategies:
                for variant in config.variants:
                    selected = flags if variant.startswith("fs/") and len(flags) > 1 else [flags[0]]
                    for include in selected:
                        for model in config.models:
                            jobs.append(Job(case_id, Strategy.LLM, model, variant, include, rep))
            if Strategy.BASELINE in config.strategies:
                jobs.append(Job(case_id, Strategy.BASELINE, None, None, True, rep))
            if Strategy.MULTI_AGENT in config.strategies:
                for model in config.models:
                    jobs.append(
                        Job(
                            case_id,
                            Strategy.MULTI_AGENT,
                            model,
                            config.multi_agent.variant,
                            flags[0],
                            rep,
                        )
                    )
    return jobs


def resolve_cases(config: RunConfig, root: Path) -> list[str]:
    if config.cases == "all":
        return list_case_ids(root)
    return list(config.cases)


def execute(
    config: RunConfig,
    *,
    root: Path,
    llm,
    results: Path,
    clock,
    run_id: str | None = None,
    resume: Path | None = None,
    redo: bool = False,
    mode: str = "LIVE",
    progress=None,
    keep_workdirs: bool = False,
    prompts_root: Path | None = None,
) -> Run:
    prompts = prompts_root or root
    now = clock()
    if resume is not None:
        run = Run.model_validate_json((resume / "run.json").read_text(encoding="utf-8"))
        run_dir = resume
        run_id = run.run_id
    else:
        run_id = run_id or _run_id(now)
        run_dir = results / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        run = Run(
            run_id=run_id,
            mode=mode,  # type: ignore[arg-type]
            status=RunStatus.RUNNING,
            started_at=now,
            pipeline_commit=_head(root),
            config=config,
            machine=_machine(),
            replays_run_id=None,
        )
        _save_run(run_dir, run)
    done = {row["attempt_key"] for row in read_jsonl(run_dir / "attempts.jsonl")}
    case_ids = resolve_cases(config, root)
    jobs = build_jobs(config, case_ids)
    if isinstance(llm, ReplayClient):
        _preflight_replay(jobs, config, root, llm, run_id, done, redo)
    journal = Journal(run_dir / "prompts.jsonl", clock)
    work_root = Path(tempfile.gettempdir()) / "tm" / run_id
    work_root.mkdir(parents=True, exist_ok=True)
    shared: dict[str, tuple[Workspace, TestExecution]] = {}
    try:
        pending = [job for job in jobs if redo or job.key(run_id) not in done]
        if config.workers <= 1:
            for job in pending:
                attempt = _one(
                    job,
                    config,
                    root,
                    llm,
                    journal,
                    prompts,
                    clock,
                    run_id,
                    shared,
                    work_root,
                    progress,
                )
                append_jsonl(run_dir / "attempts.jsonl", attempt.model_dump_json())
        else:
            prepared = []
            for job in pending:
                prepared.append(_prepare(job, config, root, llm, journal, prompts, clock, run_id, shared, progress))
            with ThreadPoolExecutor(max_workers=config.workers) as pool:
                futures = [
                    pool.submit(_finish, item, config, root, clock, work_root, keep_workdirs) for item in prepared
                ]
                for future in futures:
                    attempt = future.result()
                    append_jsonl(run_dir / "attempts.jsonl", attempt.model_dump_json())
        run = run.model_copy(update={"status": RunStatus.COMPLETED, "finished_at": clock()})
        _save_run(run_dir, run)
        return run
    except (CacheMiss, LlmUnavailable):
        run = run.model_copy(update={"status": RunStatus.ABORTED, "finished_at": clock()})
        _save_run(run_dir, run)
        raise
    except KeyboardInterrupt:
        run = run.model_copy(update={"status": RunStatus.ABORTED, "finished_at": clock()})
        _save_run(run_dir, run)
        raise
    finally:
        if not keep_workdirs and work_root.exists():
            shutil.rmtree(work_root, ignore_errors=True)


def _one(job, config, root, llm, journal, prompts, clock, run_id, shared, work_root, progress):
    prepared = _prepare(job, config, root, llm, journal, prompts, clock, run_id, shared, progress)
    return _finish(prepared, config, root, clock, work_root, keep=False)


def _prepare(job: Job, config, root, llm, journal, prompts, clock, run_id, shared, progress):
    started = clock()
    workspace, initial = shared.get(job.case_id) or _load_case(job.case_id, root, config, shared)
    public = load_public(job.case_id, root)
    key = job.key(run_id)
    variant = job.variant or ""
    context = build_context(
        public,
        workspace,
        initial,
        ContextOptions(
            budget_tokens=config.context_budget_tokens,
            include_commit_message=job.include_commit_message,
            attempt_key=key,
            variant=variant,
            model=job.model or "",
        ),
    )
    options = LlmOptions(
        temperature=config.temperature,
        seed=config.seed + job.rep,
        num_ctx=config.num_ctx,
    )

    def phase(text: str) -> None:
        if progress:
            label = variant or "baseline"
            progress(f"{job.case_id} [{label} rep{job.rep}] ▸ {text}")

    if job.strategy is Strategy.BASELINE:
        result = NaiveBaselineStrategy().propose(context, phase)
    elif job.strategy is Strategy.MULTI_AGENT:
        result = MultiAgentStrategy(
            llm,
            journal,
            prompts,
            options,
            job.model or config.models[0],
            config.max_retries,
            config.multi_agent.max_revisions,
            config.multi_agent.max_diagnoser_reruns,
            config.multi_agent.max_agent_calls,
            config.multi_agent.variant,
        ).propose(context, phase)
    else:
        result = LlmStrategy(llm, journal, prompts, options, job.model or config.models[0], config.max_retries).propose(
            context, phase
        )
    return {
        "job": job,
        "key": key,
        "run_id": run_id,
        "workspace": workspace,
        "initial": initial,
        "context": context,
        "result": result,
        "started": started,
    }


def _finish(prepared: dict, config: RunConfig, root: Path, clock, work_root: Path, keep: bool) -> Attempt:
    job: Job = prepared["job"]
    result: StrategyResult = prepared["result"]
    workspace: Workspace = prepared["workspace"]
    fresh_root = work_root / safe_dirname(prepared["key"])
    if fresh_root.exists():
        shutil.rmtree(fresh_root)
    shutil.copytree(workspace.path, fresh_root, ignore=shutil.ignore_patterns("target"))
    opts = OracleOptions(
        pit=config.pit,
        maven_timeout_s=config.maven_timeout_s,
        initial_message=prepared["context"].failure_message,
        run_tests=lambda path, selector=None: run_tests(path, selector=selector, timeout_s=config.maven_timeout_s),
        root=root,
        case_id=job.case_id,
    )
    flags: list[Flag] = []
    if prepared["context"].truncations:
        flags.append(Flag.CONTEXT_TRUNCATED)
    trace = result.agent_trace if isinstance(result.agent_trace, AgentTrace) else None
    if trace and trace.critic_rejected:
        flags.append(Flag.CRITIC_REJECTED)
    drafts: list[Draft] = []
    validation = None
    outcome = Outcome.FAILED
    applied = None
    status = result.status
    if job.strategy is Strategy.MULTI_AGENT and result.drafts:
        indexes = {0}
        if len(result.drafts) > 1:
            indexes.add(len(result.drafts) - 1)
        for index, draft in enumerate(result.drafts):
            if index not in indexes:
                drafts.append(draft)
                continue
            copy = fresh_root.parent / f"{fresh_root.name}-d{index}"
            if copy.exists():
                shutil.rmtree(copy)
            shutil.copytree(fresh_root, copy, ignore=shutil.ignore_patterns("target"))
            proposal = Proposal(
                verdict=draft.verdict,
                confidence=result.proposal.confidence if result.proposal else 0.5,
                rationale=result.proposal.rationale if result.proposal else "brouillon",
                edits=list(draft.edits),
            )
            applied_draft = apply(copy, proposal)
            validation, draft_outcome, draft_flags = evaluate(job.case_id, copy, proposal, applied_draft, opts)
            drafts.append(
                draft.model_copy(
                    update={
                        "apply": applied_draft,
                        "validation": validation,
                        "outcome": draft_outcome,
                    }
                )
            )
            flags.extend(draft_flags)
            if not keep:
                shutil.rmtree(copy, ignore_errors=True)
        if trace and trace.critic_rejected:
            outcome = Outcome.ABSTAINED
        elif drafts and drafts[-1].outcome is not None:
            outcome = drafts[-1].outcome
            applied = drafts[-1].apply
            if applied and applied.status is not AttemptStatus.OK:
                status = applied.status
    elif result.proposal is not None and status is AttemptStatus.OK:
        applied = apply(fresh_root, result.proposal)
        if applied.status is not AttemptStatus.OK:
            status = applied.status
        validation, outcome, extra = evaluate(job.case_id, fresh_root, result.proposal, applied, opts)
        flags.extend(extra)
    else:
        outcome = Outcome.ABSTAINED if result.proposal and result.proposal.verdict is Verdict.UNSURE else Outcome.FAILED
    if not keep:
        shutil.rmtree(fresh_root, ignore_errors=True)
    finished = clock()
    context = prepared["context"]
    initial = prepared["initial"]
    return Attempt(
        attempt_key=prepared["key"],
        run_id=prepared["run_id"],
        case_id=job.case_id,
        strategy=job.strategy,
        model=job.model,
        variant=job.variant,
        rep=job.rep,
        include_commit_message=job.include_commit_message,
        initial_execution=initial,
        context=ContextInfo(
            tokens_estimated=context.tokens_estimated,
            truncations=list(context.truncations),
            sha256=context.sha256,
        ),
        llm_call_ids=list(result.llm_call_ids),
        proposal=result.proposal,
        proposal_status=status,
        apply=applied if job.strategy is not Strategy.MULTI_AGENT else (drafts[-1].apply if drafts else None),
        validation=validation if not (trace and trace.critic_rejected) else (drafts[-1].validation if drafts else None),
        agent_trace=trace,
        drafts=drafts,
        outcome=outcome,
        flags=list(dict.fromkeys(flags)),
        durations_ms={"total": max(0, int((finished - prepared["started"]).total_seconds() * 1000))},
        finished_at=finished,
    )


def _load_case(case_id: str, root: Path, config: RunConfig, shared: dict) -> tuple[Workspace, TestExecution]:
    dest = Path(tempfile.gettempdir()) / "tm" / "cases" / case_id
    workspace = materialize(case_id, "after", dest, root)
    execution = run_tests(workspace.path, timeout_s=config.maven_timeout_s)
    shared[case_id] = (workspace, execution)
    return workspace, execution


def _preflight_replay(jobs, config, root, client: ReplayClient, run_id, done, redo) -> None:
    misses: list[str] = []
    for job in jobs:
        if job.strategy is Strategy.BASELINE:
            continue
        if not redo and job.key(run_id) in done:
            continue
        misses.append(job.key(run_id))
    # Le contrôle complet des clés se fait à l'appel : un cache absent lève CacheMiss.
    if False and misses:
        raise CacheMiss(misses)


def _save_run(run_dir: Path, run: Run) -> None:
    write_json_atomic(run_dir / "run.json", run.model_dump_json(indent=2))


def _run_id(now: datetime) -> str:
    stamp = now.astimezone(timezone.utc)
    return f"R-{stamp:%Y%m%d}-{stamp:%H%M%S}-{stamp.microsecond:06x}"


def _head(root: Path) -> str:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def _machine() -> dict[str, str]:
    return {
        "os": platform.platform(),
        "python": platform.python_version(),
        "machine": platform.machine(),
    }
