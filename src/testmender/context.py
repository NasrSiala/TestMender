"""Contexte de réparation borné. Ne lit que le cas public et le dépôt matérialisé."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from testmender.benchmark.materialize import Workspace, diff_main
from testmender.benchmark.public import Case
from testmender.models import TestExecution

_SIGNATURE = re.compile(r"^\s*(public|protected).+\{\s*$|^\s*(public|protected).+;$|^\s*(public|protected).+\(", re.M)


@dataclass
class ContextOptions:
    budget_tokens: int = 6000
    include_commit_message: bool = True
    attempt_key: str = ""
    variant: str = ""
    model: str = ""


@dataclass
class RepairContext:
    case_id: str
    commit_message: str
    include_commit_message: bool
    diff: str
    test_source: str
    failure_message: str
    failure_kind: str
    trace: str
    signatures: str
    tokens_estimated: int
    truncations: list[str] = field(default_factory=list)
    sha256: str = ""
    attempt_key: str = ""
    variant: str = ""
    model: str = ""

    def prompt_view(self) -> str:
        parts = [f"Cas {self.case_id}"]
        if self.include_commit_message and self.commit_message:
            parts.append("Message de commit :\n" + self.commit_message)
        parts.append("Diff src/main :\n" + self.diff)
        parts.append("Test en échec :\n" + self.test_source)
        parts.append(f"Échec ({self.failure_kind}) :\n" + self.failure_message)
        if self.trace:
            parts.append("Trace :\n" + self.trace)
        if self.signatures:
            parts.append("Signatures :\n" + self.signatures)
        return "\n\n".join(parts)


def estimate_tokens(text: str) -> int:
    return max(1, (len(text) + 3) // 4) if text else 0


def build_context(
    public_case: Case,
    workspace: Workspace,
    execution: TestExecution,
    opts: ContextOptions | None = None,
) -> RepairContext:
    options = opts or ContextOptions()
    failure = execution.failures[0] if execution.failures else None
    message = failure.message if failure else execution.compiler_output[:2000]
    kind = failure.kind if failure else execution.status.value
    trace = "\n".join(failure.trace) if failure else ""
    diff = diff_main(workspace)
    test_source = _failing_tests(workspace.path, execution)
    signatures = _signatures(workspace.path, diff)
    diff, test_source, trace, signatures, truncations = _fit(
        diff, test_source, message, trace, signatures, options.budget_tokens
    )
    context = RepairContext(
        case_id=public_case.id,
        commit_message=public_case.commit_message,
        include_commit_message=options.include_commit_message,
        diff=diff,
        test_source=test_source,
        failure_message=message,
        failure_kind=kind,
        trace=trace,
        signatures=signatures,
        tokens_estimated=0,
        truncations=truncations,
        attempt_key=options.attempt_key,
        variant=options.variant,
        model=options.model,
    )
    body = context.prompt_view()
    context.tokens_estimated = estimate_tokens(body)
    context.sha256 = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return context


def _fit(
    diff: str,
    test_source: str,
    message: str,
    trace: str,
    signatures: str,
    budget: int,
) -> tuple[str, str, str, str, list[str]]:
    truncations: list[str] = []

    def total() -> int:
        return estimate_tokens("\n".join([diff, test_source, message, trace, signatures]))

    if total() <= budget:
        return diff, test_source, trace, signatures, truncations
    signatures = ""
    truncations.append("signatures")
    if total() <= budget:
        return diff, test_source, trace, signatures, truncations
    trace = "\n".join(trace.splitlines()[:10])
    truncations.append("trace")
    if total() <= budget:
        return diff, test_source, trace, signatures, truncations
    diff = _near_hunks(diff, message + "\n" + test_source)
    truncations.append("hunks")
    if total() <= budget:
        return diff, test_source, trace, signatures, truncations
    guard = 0
    while total() > budget and (diff or trace or test_source) and guard < 24:
        guard += 1
        if len(diff) >= len(trace) and len(diff) >= len(test_source) and diff:
            diff = diff[: max(0, len(diff) // 2)]
        elif len(trace) >= len(test_source) and trace:
            shortened = "\n".join(trace.splitlines()[: max(1, len(trace.splitlines()) // 2)])
            trace = shortened if shortened != trace else trace[: max(0, len(trace) // 2)]
        else:
            test_source = test_source[: max(0, len(test_source) // 2)]
        if "reste" not in truncations:
            truncations.append("reste")
    return diff, test_source, trace, signatures, truncations


def _near_hunks(diff: str, hint: str) -> str:
    if "diff --git" not in diff:
        return diff
    tokens = {token for token in re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}", hint)}
    chunks = re.split(r"(?=diff --git )", diff)
    kept = []
    for chunk in chunks:
        if not chunk.strip():
            continue
        if tokens and any(token in chunk for token in tokens):
            kept.append(chunk)
    if not kept:
        kept = [chunk for chunk in chunks if chunk.strip()][:1]
    return "".join(kept)


def _failing_tests(workspace: Path, execution: TestExecution) -> str:
    blocks: list[str] = []
    for failure in execution.failures[:3]:
        classname = failure.test.split("#", 1)[0]
        relative = Path("src/test/java") / Path(*classname.split(".")).with_suffix(".java")
        path = workspace / relative
        if not path.exists():
            blocks.append(f"{failure.test}\n(source introuvable)")
            continue
        blocks.append(f"// {path.relative_to(workspace).as_posix()}\n{_method_or_file(path, failure.test)}")
    if not blocks and execution.compiler_output:
        blocks.append(execution.compiler_output[:2000])
    return "\n\n".join(blocks)


def _method_or_file(path: Path, test_id: str) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    method = test_id.split("#", 1)[1] if "#" in test_id else ""
    if not method or method == "compile":
        return text[:4000]
    match = re.search(rf"void\s+{re.escape(method)}\s*\([^)]*\)\s*\{{", text)
    if not match:
        return text[:4000]
    start = match.start()
    depth = 0
    for index in range(match.end() - 1, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    return text[start : start + 2000]


def _signatures(workspace: Path, diff: str) -> str:
    files = re.findall(r"\+\+\+ b/(src/main/java/\S+)", diff)
    lines: list[str] = []
    for relative in files:
        path = workspace / relative
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in _SIGNATURE.finditer(text):
            lines.append(match.group(0).strip())
    return "\n".join(lines[:40])
