"""Stratégie multi-agents : diagnostiqueur, réparateur, critique. Boucle bornée."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import ValidationError

from testmender.context import RepairContext
from testmender.llm.client import schema_sha256
from testmender.llm.journal import Journal
from testmender.llm.templates import render_messages, template_sha256
from testmender.models import (
    AgentRole,
    AgentTrace,
    AttemptStatus,
    CriticDecision,
    CriticReview,
    Diagnosis,
    Draft,
    LlmOptions,
    Proposal,
    RepairDraftResponse,
    Verdict,
)
from testmender.repair.llm_strategy import StrategyResult, _with_retry

_ROLES = {
    "diag": (AgentRole.DIAGNOSER, Diagnosis),
    "repair": (AgentRole.REPAIRER, RepairDraftResponse),
    "critic": (AgentRole.CRITIC, CriticReview),
}


class MultiAgentStrategy:
    def __init__(
        self,
        client,
        journal: Journal,
        prompts_root: Path,
        options: LlmOptions,
        model: str,
        max_retries: int,
        max_revisions: int = 2,
        max_diagnoser_reruns: int = 1,
        max_agent_calls: int = 7,
        variant: str = "ma/v1",
    ) -> None:
        self.client = client
        self.journal = journal
        self.prompts_root = prompts_root
        self.options = options
        self.model = model
        self.max_retries = max_retries
        self.max_revisions = max_revisions
        self.max_diagnoser_reruns = max_diagnoser_reruns
        self.max_agent_calls = max_agent_calls
        self.variant = variant
        self.calls = 0
        self.ids: list[str] = []

    def propose(self, context: RepairContext, progress=None) -> StrategyResult:
        self.calls = 0
        self.ids = []
        context.variant = self.variant
        diagnosis = self._ask(context, "diag", 0, progress, {})
        if isinstance(diagnosis, StrategyResult):
            return diagnosis
        if diagnosis.verdict is Verdict.UNSURE:
            return self._abstain(diagnosis, critic_rejected=False, drafts=[])
        drafts: list[Draft] = []
        revisions = 0
        diagnoser_reruns = 0
        feedback: list[str] = []
        rejected = False
        while self.calls < self.max_agent_calls:
            repair = self._ask(
                context,
                "repair",
                revisions,
                progress,
                {"diagnosis": diagnosis.model_dump_json(), "feedback": "\n".join(feedback)},
            )
            if isinstance(repair, StrategyResult):
                return repair
            review = None
            if self.calls < self.max_agent_calls:
                review_result = self._ask(
                    context,
                    "critic",
                    revisions,
                    progress,
                    {
                        "diagnosis": diagnosis.model_dump_json(),
                        "edits": json.dumps([edit.model_dump() for edit in repair.edits], ensure_ascii=False),
                    },
                )
                if isinstance(review_result, StrategyResult):
                    return review_result
                review = review_result
            draft = Draft(
                round=min(revisions, 2),
                verdict=diagnosis.verdict,
                edits=list(repair.edits),
                review=review,
            )
            drafts.append(draft)
            if review is None or review.decision is CriticDecision.ACCEPT:
                rejected = review is None
                break
            if review.decision is CriticDecision.REVISE:
                if revisions >= self.max_revisions:
                    rejected = True
                    break
                revisions += 1
                feedback = list(review.reasons)
                continue
            if diagnoser_reruns >= self.max_diagnoser_reruns or self.calls >= self.max_agent_calls:
                rejected = True
                break
            diagnoser_reruns += 1
            diagnosis = self._ask(
                context,
                "diag",
                0,
                progress,
                {"feedback": "\n".join(review.reasons)},
            )
            if isinstance(diagnosis, StrategyResult):
                return diagnosis
            feedback = []
            if diagnosis.verdict is Verdict.UNSURE:
                return self._abstain(diagnosis, critic_rejected=False, drafts=drafts)
        else:
            rejected = True
        if rejected:
            return self._abstain(
                diagnosis,
                critic_rejected=True,
                drafts=drafts,
                reasons=feedback,
                revisions=revisions,
                diagnoser_reruns=diagnoser_reruns,
            )
        proposal = Proposal(
            verdict=diagnosis.verdict,
            confidence=diagnosis.confidence,
            rationale=diagnosis.rationale,
            edits=list(drafts[-1].edits),
        )
        trace = AgentTrace(
            agent_calls=self.calls,
            revisions=min(revisions, 2),
            diagnoser_reruns=diagnoser_reruns,
            critic_rejected=False,
            final_policy="ABSTAIN_ON_REJECT",
        )
        return StrategyResult(
            status=AttemptStatus.OK,
            proposal=proposal,
            llm_call_ids=list(self.ids),
            agent_trace=trace,
            drafts=drafts,
        )

    def _abstain(
        self,
        diagnosis: Diagnosis,
        *,
        critic_rejected: bool,
        drafts: list[Draft],
        reasons: list[str] | None = None,
        revisions: int = 0,
        diagnoser_reruns: int = 0,
    ) -> StrategyResult:
        proposal = Proposal(
            verdict=Verdict.UNSURE if critic_rejected or diagnosis.verdict is Verdict.UNSURE else diagnosis.verdict,
            confidence=diagnosis.confidence,
            rationale=(reasons or [diagnosis.rationale])[0][:2000] if reasons else diagnosis.rationale,
            edits=[] if critic_rejected or diagnosis.verdict is Verdict.UNSURE else [],
        )
        if critic_rejected:
            proposal = Proposal(
                verdict=Verdict.UNSURE,
                confidence=diagnosis.confidence,
                rationale="rejet de la critique",
                edits=[],
            )
        trace = AgentTrace(
            agent_calls=self.calls,
            revisions=min(revisions, 2),
            diagnoser_reruns=min(diagnoser_reruns, 1),
            critic_rejected=critic_rejected,
            final_policy="ABSTAIN_ON_REJECT",
        )
        flags = []
        return StrategyResult(
            status=AttemptStatus.OK,
            proposal=proposal,
            llm_call_ids=list(self.ids),
            agent_trace=trace,
            drafts=drafts,
            flags=flags,
        )

    def _ask(self, context, role: str, round_index: int, progress, extra: dict):
        if self.calls >= self.max_agent_calls:
            return StrategyResult(status=AttemptStatus.LLM_TIMEOUT, proposal=None, llm_call_ids=list(self.ids))
        agent_role, model_type = _ROLES[role]
        messages, meta = render_messages(self.prompts_root, self.variant, context, role=role, extra=extra)
        schema = model_type.model_json_schema()
        digest = template_sha256(self.prompts_root, self.variant, role)
        schema_hash = schema_sha256(schema)
        last_error = None
        if self.calls >= self.max_agent_calls:
            return StrategyResult(status=AttemptStatus.LLM_TIMEOUT, proposal=None, llm_call_ids=list(self.ids))
        self.calls += 1
        call_index = self.calls
        for retry in range(self.max_retries + 1):
            if progress:
                label = {"diag": "diagnostic", "repair": "réparation", "critic": "critique"}[role]
                progress(f"{label} (tour {round_index}, appel {call_index}/{self.max_agent_calls})…")
            result = self.client.chat(messages, schema, self.options, self.model)
            try:
                parsed = model_type.model_validate_json(result.content)
            except ValidationError as exc:
                error = "SCHEMA_ERROR" if result.content.strip().startswith("{") else "INVALID_JSON"
                self.ids.append(
                    self.journal.record(
                        attempt_key=context.attempt_key,
                        model=self.model,
                        options=self.options,
                        variant=self.variant,
                        version=meta.version,
                        template_sha256=digest,
                        schema_sha256=schema_hash,
                        messages=messages,
                        result=result,
                        parsed_ok=False,
                        error=error,
                        retry_index=retry,
                        agent_role=agent_role,
                        agent_round=round_index,
                    )
                )
                last_error = exc
                messages = _with_retry(messages, result.content, str(exc)[:500])
                continue
            self.ids.append(
                self.journal.record(
                    attempt_key=context.attempt_key,
                    model=self.model,
                    options=self.options,
                    variant=self.variant,
                    version=meta.version,
                    template_sha256=digest,
                    schema_sha256=schema_hash,
                    messages=messages,
                    result=result,
                    parsed_ok=True,
                    error=None,
                    retry_index=retry,
                    agent_role=agent_role,
                    agent_round=round_index,
                )
            )
            return parsed
        return StrategyResult(
            status=AttemptStatus.INVALID_OUTPUT,
            proposal=None,
            llm_call_ids=list(self.ids),
            raw_response=str(last_error or ""),
        )
