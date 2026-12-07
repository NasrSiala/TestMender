"""Journal de prompts : une ligne par appel, y compris relances et cache."""

from __future__ import annotations

from pathlib import Path

from testmender.llm.client import LlmResult
from testmender.models import AgentRole, LlmCall, LlmOptions, Message
from testmender.store import append_jsonl


class Journal:
    def __init__(self, path: Path, clock) -> None:
        self.path = path
        self.clock = clock
        self.count = 0

    def record(
        self,
        *,
        attempt_key: str,
        model: str,
        options: LlmOptions,
        variant: str,
        version: str,
        template_sha256: str,
        schema_sha256: str,
        messages: list[Message],
        result: LlmResult,
        parsed_ok: bool,
        error: str | None,
        retry_index: int,
        agent_role: AgentRole | None = None,
        agent_round: int | None = None,
    ) -> str:
        self.count += 1
        call_id = f"{result.cache_key[:16]}-{retry_index}-{self.count}"
        call = LlmCall(
            call_id=call_id,
            attempt_key=attempt_key,
            timestamp=self.clock(),
            model=model,
            options=options,
            variant=variant,
            version=version,
            template_sha256=template_sha256,
            schema_sha256=schema_sha256,
            messages=messages,
            raw_response=result.content,
            parsed_ok=parsed_ok,
            error=error,  # type: ignore[arg-type]
            retry_index=retry_index,
            prompt_tokens=result.prompt_tokens,
            completion_tokens=result.completion_tokens,
            latency_ms=result.latency_ms,
            cache_hit=result.cache_hit,
            cache_key=result.cache_key,
            agent_role=agent_role,
            agent_round=agent_round,
        )
        append_jsonl(self.path, call.model_dump_json())
        return call_id
