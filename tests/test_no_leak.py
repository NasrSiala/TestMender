"""Les prompts rendus pour les cas publics ne contiennent pas la vérité terrain."""

from __future__ import annotations

from pathlib import Path

from testmender.benchmark.materialize import materialize
from testmender.benchmark.public import list_case_ids, load_public
from testmender.context import build_context
from testmender.llm.templates import render_messages
from testmender.models import ExecStatus, TestExecution

ROOT = Path(__file__).resolve().parents[1]


def test_rendered_prompts_do_not_contain_secret_lines() -> None:
    truth = ROOT / "benchmark" / "truth"
    if not truth.exists() or not list_case_ids(ROOT):
        return
    public_blob = _read_tree(ROOT / "sut") + _read_tree(ROOT / "benchmark" / "cases")
    public_blob += _read_tree(ROOT / "prompts")
    secrets = []
    for path in truth.rglob("*"):
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if len(stripped) < 40 or stripped in public_blob:
                continue
            secrets.append(stripped)
    leaks = []
    for case_id in list_case_ids(ROOT)[:12]:
        workspace = materialize(case_id, "after", ROOT / "work" / "noleak" / case_id, ROOT)
        execution = TestExecution(
            status=ExecStatus.FAIL,
            tests_run=1,
            failures=[
                {
                    "test": "com.shopcart.model.CartTest#itemCountSumsQuantities",
                    "kind": "ASSERTION",
                    "message": "expected: <3> but was: <2>",
                    "trace": ["at CartTest"],
                }
            ],
            duration_ms=1,
        )
        context = build_context(load_public(case_id, ROOT), workspace, execution)
        rendered = context.prompt_view()
        for variant in ("zs/v1", "fs/v1", "cot/v1"):
            messages, _meta = render_messages(ROOT, variant, context)
            rendered += "\n" + "\n".join(message.content for message in messages)
        for role in ("diag", "repair", "critic"):
            extra = {"diagnosis": "{}", "edits": "[]", "feedback": ""}
            messages, _meta = render_messages(ROOT, "ma/v1", context, role=role, extra=extra)
            rendered += "\n" + "\n".join(message.content for message in messages)
        for secret in secrets:
            if secret in rendered:
                leaks.append(case_id)
                break
    assert leaks == []


def _read_tree(path: Path) -> str:
    if not path.exists():
        return ""
    parts = []
    for file in path.rglob("*"):
        if file.is_file() and file.suffix not in {".jar", ".class"}:
            parts.append(file.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)
