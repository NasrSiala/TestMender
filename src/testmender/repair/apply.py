"""Application search/replace, périmètre et API interdites."""

from __future__ import annotations

from pathlib import Path

from testmender.models import ApplyResult, AttemptStatus, Edit, Proposal, Verdict

FORBIDDEN = (
    ("Runtime.exec", "Runtime.exec"),
    ("ProcessBuilder", "ProcessBuilder"),
    ("java.net.", "java.net"),
    ("System.exit", "System.exit"),
    ("Files.delete", "Files.delete"),
    ("java.lang.reflect", "java.lang.reflect"),
)


def apply(workspace: Path, proposal: Proposal) -> ApplyResult:
    blocked = scope_violation(proposal)
    if blocked is not None:
        return blocked
    prepared: list[tuple[Path, Edit, str]] = []
    for edit in proposal.edits:
        path = workspace / edit.path
        if not path.is_file():
            return ApplyResult(status=AttemptStatus.PATCH_FAILED, detail=f"fichier absent : {edit.path}")
        forbidden = _forbidden(edit.replace)
        if forbidden:
            return ApplyResult(
                status=AttemptStatus.FORBIDDEN_API,
                detail=forbidden,
                touched_main=edit.path.startswith("src/main/"),
                touched_test=edit.path.startswith("src/test/"),
            )
        text = path.read_text(encoding="utf-8")
        count = text.count(edit.search)
        if count != 1:
            return ApplyResult(
                status=AttemptStatus.PATCH_FAILED,
                detail=f"{edit.path}: {count} occurrence(s)",
            )
        prepared.append((path, edit, text.replace(edit.search, edit.replace, 1)))
    changed: list[str] = []
    for path, edit, updated in prepared:
        path.write_text(updated, encoding="utf-8", newline="\n")
        changed.append(edit.path)
    return ApplyResult(
        status=AttemptStatus.OK,
        files_changed=changed,
        touched_main=any(path.startswith("src/main/") for path in changed),
        touched_test=any(path.startswith("src/test/") for path in changed),
        detail="",
    )


def scope_violation(proposal: Proposal) -> ApplyResult | None:
    if proposal.verdict is Verdict.UNSURE:
        if proposal.edits:
            return ApplyResult(status=AttemptStatus.SCOPE_VIOLATION, detail="UNSURE avec modifications")
        return ApplyResult(status=AttemptStatus.OK, detail="abstention")
    mains = [edit for edit in proposal.edits if edit.path.startswith("src/main/")]
    tests = [edit for edit in proposal.edits if edit.path.startswith("src/test/")]
    other = [edit for edit in proposal.edits if edit not in mains and edit not in tests]
    if other:
        return ApplyResult(status=AttemptStatus.SCOPE_VIOLATION, detail="chemin hors sources")
    if proposal.verdict is Verdict.OBSOLETE_TEST and mains:
        return ApplyResult(status=AttemptStatus.SCOPE_VIOLATION, detail="test obsolète : src/main interdit")
    if proposal.verdict is Verdict.REAL_BUG and not mains:
        return ApplyResult(status=AttemptStatus.SCOPE_VIOLATION, detail="vrai bug : src/main requis")
    return None


def _forbidden(text: str) -> str:
    for needle, label in FORBIDDEN:
        if needle in text:
            return label
    return ""


def single_edit(path: str, search: str, replace: str) -> Edit:
    return Edit(path=path, search=search, replace=replace)
