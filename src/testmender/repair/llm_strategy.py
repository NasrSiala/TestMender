"""Appel LLM unique avec au plus deux relances."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from testmender.context import RepairContext
from testmender.llm.client import LlmResult, LlmTimeout, LlmUnavailable
from testmender.llm.journal import Journal
from testmender.llm.templates import render_messages, template_sha256
from testmender.models import (
    AgentRole,
    AttemptStatus,
    LlmOptions,
    Message,
    Proposal,
)
from testmender.repair.apply import ApplyResult


@dataclass
class StrategyResult:
    status: AttemptStatus
    proposal: Proposal | None
    llm_call_ids: list[str] = field(default_factory=list)
    agent_trace: object | None = None
    drafts: list = field(default_factory=list)
    raw_response: str = ""
    flags: list = field(default_factory=list)


class LlmStrategy:
    def __init__(
        self,
        client,
        journal: Journal,
        prompts_root: Path,
        options: LlmOptions,
        model: str,
        max_retries: int,
    ) -> None:
        self.client = client
        self.journal = journal
        self.prompts_root = prompts_root
        self.options = options
        self.model = model
        self.max_retries = max_retries

    def propose(self, context: RepairContext, progress=None) -> StrategyResult:
        variant = context.variant or "fs/v1"
        messages, meta = render_messages(self.prompts_root, variant, context)
        schema = Proposal.model_json_schema()
        digest = template_sha256(self.prompts_root, variant)
        schema_hash = __import__("testmender.llm.client", fromlist=["schema_sha256"]).schema_sha256(schema)
        ids: list[str] = []
        last = ""
        error_code: str | None = None
        for retry in range(self.max_retries + 1):
            if progress:
                progress("LLM…")
            try:
                result = self.client.chat(messages, schema, self.options, self.model)
            except LlmTimeout:
                self._journal_timeout(context, meta.version, digest, schema_hash, messages, retry)
                return StrategyResult(
                    status=AttemptStatus.LLM_TIMEOUT,
                    proposal=None,
                    llm_call_ids=ids,
                    raw_response=last,
                )
            except LlmUnavailable:
                raise
            last = result.content
            try:
                proposal = Proposal.model_validate_json(result.content)
            except ValidationError as exc:
                error_code = "SCHEMA_ERROR" if result.content.strip().startswith("{") else "INVALID_JSON"
                ids.append(
                    self._record(
                        context,
                        meta.version,
                        digest,
                        schema_hash,
                        messages,
                        result,
                        False,
                        error_code,
                        retry,
                    )
                )
                if retry == self.max_retries:
                    break
                messages = _with_retry(messages, result.content, str(exc)[:500])
                continue
            ids.append(self._record(context, meta.version, digest, schema_hash, messages, result, True, None, retry))
            return StrategyResult(status=AttemptStatus.OK, proposal=proposal, llm_call_ids=ids, raw_response=last)
        return StrategyResult(
            status=AttemptStatus.INVALID_OUTPUT,
            proposal=None,
            llm_call_ids=ids,
            raw_response=last,
        )

    def _record(
        self,
        context,
        version,
        digest,
        schema_hash,
        messages,
        result: LlmResult,
        parsed_ok,
        error,
        retry,
        role: AgentRole | None = None,
        agent_round: int | None = None,
    ) -> str:
        from testmender.llm.client import schema_sha256

        return self.journal.record(
            attempt_key=context.attempt_key,
            model=self.model,
            options=self.options,
            variant=context.variant or "fs/v1",
            version=version,
            template_sha256=digest,
            schema_sha256=schema_hash or schema_sha256({}),
            messages=messages,
            result=result,
            parsed_ok=parsed_ok,
            error=error,
            retry_index=retry,
            agent_role=role,
            agent_round=agent_round,
        )

    def _journal_timeout(self, context, version, digest, schema_hash, messages, retry) -> None:
        empty = LlmResult("", 0, 0, self.options.num_ctx, False, "timeout")
        self.journal.record(
            attempt_key=context.attempt_key,
            model=self.model,
            options=self.options,
            variant=context.variant or "fs/v1",
            version=version,
            template_sha256=digest,
            schema_sha256=schema_hash,
            messages=messages,
            result=empty,
            parsed_ok=False,
            error="TIMEOUT",
            retry_index=retry,
        )


def _with_retry(messages: list[Message], raw: str, error: str) -> list[Message]:
    return [
        *messages,
        Message(role="assistant", content=raw[:4000]),
        Message(
            role="user",
            content="JSON refusé : " + error + "\nRéponds uniquement par un JSON valide.",
        ),
    ]


def noop_apply() -> ApplyResult:
    return ApplyResult(status=AttemptStatus.OK)
