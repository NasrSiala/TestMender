"""Gabarits de prompts versionnés. Les exemples few-shot ne viennent pas du benchmark."""

from __future__ import annotations

from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from testmender.context import RepairContext
from testmender.models import AgentRole, Message, PromptTemplateMeta


def prompts_dir(root: Path) -> Path:
    return root / "prompts"


def load_meta(root: Path, variant: str, role: str | None = None) -> PromptTemplateMeta:
    family, version = variant.split("/", 1)
    name = f"{version}.{role}.meta.yaml" if role else f"{version}.meta.yaml"
    path = prompts_dir(root) / family / name
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return PromptTemplateMeta.model_validate(data)


def render_messages(
    root: Path,
    variant: str,
    context: RepairContext,
    role: str | None = None,
    extra: dict | None = None,
) -> tuple[list[Message], PromptTemplateMeta]:
    family, version = variant.split("/", 1)
    filename = f"{version}.{role}.j2" if role else f"{version}.j2"
    meta = load_meta(root, variant, role)
    environment = Environment(
        loader=FileSystemLoader(prompts_dir(root) / family),
        undefined=StrictUndefined,
        autoescape=False,
        keep_trailing_newline=True,
    )
    template = environment.get_template(filename)
    values = {
        "case_id": context.case_id,
        "include_commit_message": context.include_commit_message,
        "commit_message": context.commit_message if context.include_commit_message else "",
        "diff": context.diff,
        "test_source": context.test_source,
        "failure_message": context.failure_message,
        "failure_kind": context.failure_kind,
        "trace": context.trace,
        "signatures": context.signatures,
        "body": context.prompt_view(),
        "feedback": "",
        "diagnosis": "",
        "edits": "",
    }
    if extra:
        values.update(extra)
    rendered = template.render(**values).strip()
    system, user = _split(rendered)
    messages = [
        Message(role="system", content=system),
        Message(role="user", content=user),
    ]
    return messages, meta


def template_sha256(root: Path, variant: str, role: str | None = None) -> str:
    import hashlib

    family, version = variant.split("/", 1)
    filename = f"{version}.{role}.j2" if role else f"{version}.j2"
    text = (prompts_dir(root) / family / filename).read_text(encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _split(rendered: str) -> tuple[str, str]:
    if "---USER---" not in rendered:
        return "Tu réponds uniquement par un objet JSON valide.", rendered
    system, user = rendered.split("---USER---", 1)
    return system.strip(), user.strip()


def role_value(role: str | None) -> AgentRole | None:
    if role is None:
        return None
    return AgentRole(role.upper())
