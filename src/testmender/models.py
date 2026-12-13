"""Modèles de données TestMender (Schéma v1.1.0, schema_version = 1).

Source de vérité exécutable du schéma (T2.1).
Génération des JSON Schema : python -m testmender.models --out schemas/
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal, Optional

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
    CRITIC_REJECTED = "CRITIC_REJECTED"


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


class Strategy(str, Enum):
    LLM = "LLM"
    BASELINE = "BASELINE"
    MULTI_AGENT = "MULTI_AGENT"


class AgentRole(str, Enum):
    DIAGNOSER = "DIAGNOSER"
    REPAIRER = "REPAIRER"
    CRITIC = "CRITIC"


class CriticDecision(str, Enum):
    ACCEPT = "ACCEPT"
    REVISE = "REVISE"
    REJECT_VERDICT = "REJECT_VERDICT"


class MaPolicy(str, Enum):
    NO_CRITIC = "NO_CRITIC"
    ABSTAIN_ON_REJECT = "ABSTAIN_ON_REJECT"
    SUBMIT_ON_REJECT = "SUBMIT_ON_REJECT"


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
    base_patch: Optional[str] = None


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
    def _sentinels_for_obsolete(self) -> "Truth":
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
    oracle: Optional[TestExecution] = None
    sentinels: list[SentinelResult] = []
    heuristics: list[Flag] = []
    pit: Optional[PitScores] = None
    verdict_correct: bool


# ---------- Multi-agents (F-18, ADR-13) ----------
class Diagnosis(Strict):
    """Réponse de l'agent diagnostiqueur (aucune modification)."""

    verdict: Verdict
    confidence: float = Field(ge=0, le=1)
    rationale: str = Field(max_length=2000)


class RepairDraftResponse(Strict):
    """Réponse de l'agent réparateur."""

    rationale: str = Field(max_length=2000)
    edits: list[Edit] = []


class CriticReview(Strict):
    """Réponse de l'agent critique (statique, jamais utilisée pour l'issue)."""

    decision: CriticDecision
    reasons: list[str] = Field(default=[], max_length=5)
    suspected_masking: bool = False

    @field_validator("reasons")
    @classmethod
    def _short_reasons(cls, v: list[str]) -> list[str]:
        if any(len(r) > 300 for r in v):
            raise ValueError("motif de la critique > 300 caractères")
        return v


class Draft(Strict):
    round: int = Field(ge=0, le=2)
    verdict: Verdict
    edits: list[Edit] = []
    review: Optional[CriticReview] = None
    apply: Optional[ApplyResult] = None
    validation: Optional[Validation] = None
    outcome: Optional[Outcome] = None


class AgentTrace(Strict):
    agent_calls: int = Field(ge=0, le=7)
    revisions: int = Field(ge=0, le=2)
    diagnoser_reruns: int = Field(ge=0, le=1)
    critic_rejected: bool
    final_policy: Literal["ABSTAIN_ON_REJECT"] = "ABSTAIN_ON_REJECT"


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
    strategy: Strategy
    model: Optional[str] = None
    variant: Optional[str] = None
    rep: int = Field(ge=0)
    include_commit_message: bool
    initial_execution: TestExecution
    context: Optional[ContextInfo] = None
    llm_call_ids: list[str] = Field(default=[], max_length=21)
    proposal: Optional[Proposal] = None
    proposal_status: AttemptStatus = AttemptStatus.OK
    apply: Optional[ApplyResult] = None
    validation: Optional[Validation] = None
    agent_trace: Optional[AgentTrace] = None
    drafts: list[Draft] = []
    outcome: Outcome
    flags: list[Flag] = []
    durations_ms: dict[str, int]
    finished_at: datetime

    @model_validator(mode="after")
    def _call_budget(self) -> "Attempt":
        limit = {Strategy.LLM: 3, Strategy.BASELINE: 0, Strategy.MULTI_AGENT: 21}[self.strategy]
        if len(self.llm_call_ids) > limit:
            raise ValueError(f"{len(self.llm_call_ids)} appels LLM > {limit} pour {self.strategy.value}")
        if self.strategy is not Strategy.MULTI_AGENT and (self.agent_trace or self.drafts):
            raise ValueError("agent_trace et drafts réservés à MULTI_AGENT")
        return self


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
    raw_response: Optional[str] = None
    parsed_ok: bool
    error: Optional[Literal["INVALID_JSON", "SCHEMA_ERROR", "TIMEOUT", "UNAVAILABLE"]] = None
    retry_index: int = Field(ge=0, le=2)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0
    cache_hit: bool
    cache_key: str
    agent_role: Optional[AgentRole] = None
    agent_round: Optional[int] = Field(default=None, ge=0, le=2)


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
    variant: Literal["zs", "fs", "cot", "ma"]
    role: Optional[AgentRole] = None  # obligatoire pour "ma", interdit sinon
    version: str = Field(pattern=r"^v\d+$")
    parent: Optional[str] = None
    description: str
    include_commit_message: bool = True

    @model_validator(mode="after")
    def _role_for_ma(self) -> "PromptTemplateMeta":
        if (self.variant == "ma") != (self.role is not None):
            raise ValueError("role obligatoire pour la variante ma, interdit sinon")
        return self


# ---------- Exécution et métriques ----------
class MultiAgentConfig(Strict):
    variant: str = "ma/v1"
    max_revisions: int = Field(default=2, ge=0, le=2)
    max_diagnoser_reruns: int = Field(default=1, ge=0, le=1)
    max_agent_calls: int = Field(default=7, ge=3, le=7)


class RunConfig(Strict):
    models: list[str] = ["qwen2.5-coder:3b-instruct-q4_K_M"]
    variants: list[str] = ["fs/v1"]
    strategies: list[Strategy] = [Strategy.LLM, Strategy.BASELINE]
    multi_agent: "MultiAgentConfig" = Field(default_factory=lambda: MultiAgentConfig())
    reps: int = Field(default=1, ge=1)
    temperature: float = 0.0
    seed: int = 42
    num_ctx: int = 8192
    require_gpu: bool = True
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
    finished_at: Optional[datetime] = None
    pipeline_commit: str
    config: RunConfig
    machine: dict[str, str]
    replays_run_id: Optional[str] = None


class Rate(Strict):
    value: float
    ci_low: float
    ci_high: float
    num: int
    den: int


class MetricSet(Strict):
    schema_version: Literal[1] = 1
    run_id: str
    strategy: Strategy
    model: Optional[str]
    variant: Optional[str]
    include_commit_message: bool
    policy: Optional[MaPolicy] = None  # MULTI_AGENT seulement
    rep: Optional[int]  # None = toutes répétitions confondues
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
    rep_agreement: Optional[float] = None
    pit_delta_mean: Optional[float] = None
    kappa: Optional[float] = None
    critic_stats: Optional[dict[str, Rate | float]] = None  # MULTI_AGENT seulement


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
        Diagnosis,
        RepairDraftResponse,
        CriticReview,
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
