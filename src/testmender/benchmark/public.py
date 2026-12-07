"""Chargement des cas publics. N'importe jamais la vérité terrain."""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from pydantic import ValidationError

from testmender.models import Case

_ID = re.compile(r"^C\d{2}$")


class CaseNotFound(Exception):
    def __init__(self, case_id: str) -> None:
        super().__init__(case_id)
        self.case_id = case_id


class ManifestInvalid(Exception):
    pass


def cases_root(root: Path) -> Path:
    return root / "benchmark" / "cases"


def retired_ids(root: Path) -> set[str]:
    path = root / "benchmark" / "RETIRED.md"
    if not path.exists():
        return set()
    found = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        token = line.strip()
        if _ID.match(token):
            found.add(token)
    return found


def list_case_ids(root: Path) -> list[str]:
    base = cases_root(root)
    if not base.exists():
        return []
    return sorted(path.name for path in base.iterdir() if path.is_dir() and _ID.match(path.name))


def load_public(case_id: str, root: Path) -> Case:
    path = cases_root(root) / case_id / "case.yaml"
    if not path.exists():
        raise CaseNotFound(case_id)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    try:
        case = Case.model_validate(data)
    except ValidationError as exc:
        raise ManifestInvalid(f"{path}: {exc}") from exc
    if case.id != case_id:
        raise ManifestInvalid(f"{path}: id {case.id} ≠ dossier {case_id}")
    return case
