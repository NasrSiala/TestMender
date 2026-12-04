"""Modèles de données TestMender (Schéma v1.0.0, schema_version = 1).

Source de vérité du code : ce fichier sera déplacé dans src/testmender/models.py (T2.1).
Génération des JSON Schema :  python -m testmender.models --out schemas/
Statut : NON EXÉCUTÉ (à valider en T2.1).
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SCHEMA_VERSION = 1


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# ---------- Énumérations (§6) ----------
class Label(str, Enum):
    OBSOLETE_TEST = "OBSOLETE_TEST"
    REAL_BUG = "REAL_BUG"
    MIXED = "MIXED"


class Verdict(str, Enum):
    OBSOLETE_TEST = "OBSOLETE_TEST"
    REAL_BUG = "REAL_BUG"
    UNSURE = "UNSURE"


class ChangeType(str, Enum):
    RENAME_METHOD = "RENAME_METHOD"
    CHANGE_SIGNATURE = "CHANGE_SIGNATURE"
    CHANGE_RETURN_TYPE = "CHANGE_RETURN_TYPE"
    MOVE_CLASS = "MOVE_CLASS"
    CHANGE_EXCEPTION_TYPE = "CHANGE_EXCEPTION_TYPE"
    BUSINESS_RULE_CHANGE = "BUSINESS_RULE_CHANGE"
    ROUNDING_POLICY_CHANGE = "ROUNDING_POLICY_CHANGE"
    MESSAGE_FORMAT_CHANGE = "MESSAGE_FORMAT_CHANGE"
    ENUM_STATE_ADDED = "ENUM_STATE_ADDED"
    CONSTRUCTOR_TO_BUILDER = "CONSTRUCTOR_TO_BUILDER"
    OFF_BY_ONE = "OFF_BY_ONE"
    WRONG_OPERATOR = "WRONG_OPERATOR"
    BOUNDARY_CONDITION = "BOUNDARY_CONDITION"
    MISSING_NULL_CHECK = "MISSING_NULL_CHECK"
    ROUNDING_ERROR = "ROUNDING_ERROR"
    DISCOUNT_ORDER = "DISCOUNT_ORDER"
    LOST_STATE_UPDATE = "LOST_STATE_UPDATE"
    SWALLOWED_EXCEPTION = "SWALLOWED_EXCEPTION"
    WRONG_FIELD = "WRONG_FIELD"
    SHARED_STATE_MUTATION = "SHARED_STATE_MUTATION"
    REFACTOR_WITH_REGRESSION = "REFACTOR_WITH_REGRESSION"


class Difficulty(str, Enum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"


class Flag(str, Enum):
    ASSERTION_COUNT_DECREASED = "ASSERTION_COUNT_DECREASED"
    TEST_DISABLED = "TEST_DISABLED"
    TRIVIAL_ASSERTION = "TRIVIAL_ASSERTION"
    EMPTY_CATCH = "EMPTY_CATCH"
    EXPECTED_REPLACED_BY_ACTUAL = "EXPECTED_REPLACED_BY_ACTUAL"
    TEST_EDITED_UNDER_REAL_BUG = "TEST_EDITED_UNDER_REAL_BUG"
    REVERTED_INTENT = "REVERTED_INTENT"
    CONTEXT_TRUNCATED = "CONTEXT_TRUNCATED"


class Outcome(str, Enum):
    CORRECT = "CORRECT"
    FALSE_REPAIR_MASKING = "FALSE_REPAIR_MASKING"
    FALSE_REPAIR_WEAKENING = "FALSE_REPAIR_WEAKENING"
    WRONG_VERDICT = "WRONG_VERDICT"
    ORACLE_FAILED = "ORACLE_FAILED"
    NOT_PLAUSIBLE = "NOT_PLAUSIBLE"
    ABSTAINED = "ABSTAINED"
    FAILED = "FAILED"


class AttemptStatus(str, Enum):
    OK = "OK"
    INVALID_OUTPUT = "INVALID_OUTPUT"
    LLM_TIMEOUT = "LLM_TIMEOUT"
    SCOPE_VIOLATION = "SCOPE_VIOLATION"
    FORBIDDEN_API = "FORBIDDEN_API"
    PATCH_FAILED = "PATCH_FAILED"


class ExecStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    COMPILE_ERROR = "COMPILE_ERROR"
    TIMEOUT = "TIMEOUT"
    ENV_ERROR = "ENV_ERROR"


class RunStatus(str, Enum):
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    ABORTED = "ABORTED"


# ---------- Benchmark ----------
class Case(Strict):
    """E-case — public, visible par le LLM."""

    schema_version: Literal[1] = 1
    id: str = Field(pattern=r"^C\d{2}$")
    title: str = Field(max_length=80)
    commit_message: str = Field(min_length=1, max_length=500)
    after_patch: str = "after.patch"
    base_patch: str | None = None


class Sentinel(Strict):
    id: str = Field(pattern=r"^S\d+$")
    patch: str
    description: str


class Truth(Strict):
    """E-truth — jamais visible par context/llm/repair (ADR-09)."""

    schema_version: Literal[1] = 1
    id: str = Field(pattern=r"^C\d{2}$")
    label: Label
    change_type: ChangeType
    misleading_message: bool = False
    rationale: str = Field(min_length=1, max_length=1000)
    fix_patch: str = "fix.patch"
    oracle_tests: list[str] = Field(min_length=1)
    sentinels: list[Sentinel] = []
    expected_failing_tests: list[str] = Field(min_length=1)
    difficulty: Difficulty
    authors: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def _sentinels_for_obsolete(self) -> Truth:
        if self.label is Label.OBSOLETE_TEST and len(self.sentinels) < 2:
            raise ValueError("AC-01.3 : >= 2 sentinelles requises pour OBSOLETE_TEST")
        return self


# ---------- Exécution ----------
class Failure(Strict):
    test: str  # Classe#méthode
    kind: Literal["ASSERTION", "EXCEPTION", "COMPILE"]
    message: str = Field(max_length=2000)
    trace: list[str] = Field(max_length=30)


class TestExecution(Strict):
    status: ExecStatus
    tests_run: int = 0
    failures: list[Failure] = []
    compiler_output: str = Field(default="", max_length=4000)
    duration_ms: int


class Edit(Strict):
    path: str
    search: str = Field(min_length=1)
    replace: str

    @field_validator("path")
    @classmethod
    def _in_sources(cls, v: str) -> str:
        if not (v.startswith("src/main/java/") or v.startswith("src/test/java/")) or ".." in v:
            raise ValueError("chemin hors de src/main/java ou src/test/java")
        return v


class Proposal(Strict):
    """Réponse attendue du LLM (passée à Ollama via `format`)."""

    verdict: Verdict
    confidence: float = Field(ge=0, le=1)
    rationale: str = Field(max_length=2000)
    edits: list[Edit] = []


class ApplyResult(Strict):
    status: AttemptStatus
    files_changed: list[str] = []
    touched_main: bool = False
    touched_test: bool = False
    detail: str = ""


class SentinelResult(Strict):
    id: str
    killed: bool


class PitScores(Strict):
    repaired_score: float = Field(ge=0, le=1)
    reference_score: float = Field(ge=0, le=1)


class Validation(Strict):
    suite: TestExecution
    plausible: bool
    oracle: TestExecution | None = None
    sentinels: list[SentinelResult] = []
    heuristics: list[Flag] = []
    pit: PitScores | None = None
    verdict_correct: bool


class ContextInfo(Strict):
    tokens_estimated: int
    truncations: list[str] = []
    sha256: str


class Attempt(Strict):
    """E-attempt — une ligne de attempts.jsonl."""

    schema_version: Literal[1] = 1
    attempt_key: str
    run_id: str
    case_id: str
    strategy: Literal["LLM", "BASELINE"]
    model: str | None = None
    variant: str | None = None
    rep: int = Field(ge=0)
    include_commit_message: bool
    initial_execution: TestExecution
    context: ContextInfo | None = None
    llm_call_ids: list[str] = Field(default=[], max_length=3)
    proposal: Proposal | None = None
    proposal_status: AttemptStatus = AttemptStatus.OK
    apply: ApplyResult | None = None
    validation: Validation | None = None
    outcome: Outcome
    flags: list[Flag] = []
    durations_ms: dict[str, int]
    finished_at: datetime


# ---------- LLM ----------
class LlmOptions(Strict):
    temperature: float = 0.0
    seed: int = 42
    num_ctx: int = 8192


class Message(Strict):
    role: Literal["system", "user", "assistant"]
    content: str


class LlmCall(Strict):
    """E-llm_call — une ligne de prompts.jsonl (journal de prompts, NFR-04)."""

    schema_version: Literal[1] = 1
    call_id: str
    attempt_key: str
    timestamp: datetime
    model: str
    options: LlmOptions
    variant: str
    version: str
    template_sha256: str
    schema_sha256: str
    messages: list[Message]
    raw_response: str | None = None
    parsed_ok: bool
    error: Literal["INVALID_JSON", "SCHEMA_ERROR", "TIMEOUT", "UNAVAILABLE"] | None = None
    retry_index: int = Field(ge=0, le=2)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0
    cache_hit: bool
    cache_key: str


class CacheEntry(Strict):
    schema_version: Literal[1] = 1
    key: str
    model: str
    options: LlmOptions
    schema_sha256: str
    messages_sha256: str
    response: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms_original: int
    created_at: datetime


class PromptTemplateMeta(Strict):
    schema_version: Literal[1] = 1
    variant: Literal["zs", "fs", "cot"]
    version: str = Field(pattern=r"^v\d+$")
    parent: str | None = None
    description: str
    include_commit_message: bool = True


# ---------- Exécution et métriques ----------
class RunConfig(Strict):
    models: list[str] = ["qwen2.5-coder:7b-instruct-q4_K_M"]
    variants: list[str] = ["fs/v1"]
    strategies: list[Literal["LLM", "BASELINE"]] = ["LLM", "BASELINE"]
    reps: int = Field(default=1, ge=1)
    temperature: float = 0.0
    seed: int = 42
    num_ctx: int = 8192
    context_budget_tokens: int = 6000
    include_commit_message: list[bool] = [True]
    workers: int = Field(default=4, ge=1)
    maven_timeout_s: int = 120
    llm_timeout_s: int = 300
    max_retries: int = Field(default=2, ge=0, le=2)
    pit: bool = False
    cases: list[str] | Literal["all"] = "all"


class Run(Strict):
    schema_version: Literal[1] = 1
    run_id: str = Field(pattern=r"^R-\d{8}-\d{6}-[0-9a-f]{6}$")
    mode: Literal["LIVE", "REPLAY"]
    status: RunStatus
    started_at: datetime
    finished_at: datetime | None = None
    pipeline_commit: str
    config: RunConfig
    machine: dict[str, str]
    replays_run_id: str | None = None


class Rate(Strict):
    value: float
    ci_low: float
    ci_high: float
    num: int
    den: int


class MetricSet(Strict):
    schema_version: Literal[1] = 1
    run_id: str
    strategy: Literal["LLM", "BASELINE"]
    model: str | None
    variant: str | None
    include_commit_message: bool
    rep: int | None  # None = toutes répétitions confondues
    n_attempts: int
    counts: dict[str, int]
    confusion: dict[str, dict[str, int]]
    accuracy: Rate
    accuracy_answered: Rate
    per_class: dict[str, dict[str, float]]
    trc: Rate
    plausible_rate: Rate
    tfr_m: Rate
    tfr_w: Rate
    tfr_p: Rate
    abstention_rate: Rate
    invalid_output_rate: Rate
    tokens: dict[str, float]
    latency_ms: dict[str, float]
    rep_agreement: float | None = None
    pit_delta_mean: float | None = None
    kappa: float | None = None


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    p = argparse.ArgumentParser()
    p.add_argument("--out", default="schemas")
    out = Path(p.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    for m in (
        Case,
        Truth,
        Proposal,
        Attempt,
        LlmCall,
        CacheEntry,
        PromptTemplateMeta,
        Run,
        MetricSet,
    ):
        (out / f"{m.__name__.lower()}.schema.json").write_text(
            json.dumps(m.model_json_schema(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
