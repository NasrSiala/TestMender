"""Vérité terrain. Seuls oracle, metrics, validate et l'outillage d'auteur l'importent."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from testmender.benchmark.materialize import Workspace, apply_patch, copy_oracles, materialize
from testmender.benchmark.public import ManifestInvalid
from testmender.models import Truth


class TruthNotFound(Exception):
    def __init__(self, case_id: str) -> None:
        super().__init__(case_id)
        self.case_id = case_id


def truth_root(root: Path) -> Path:
    return root / "benchmark" / "truth"


def load_truth(case_id: str, root: Path) -> Truth:
    path = truth_root(root) / case_id / "truth.yaml"
    if not path.exists():
        raise TruthNotFound(case_id)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    try:
        truth = Truth.model_validate(data)
    except ValidationError as exc:
        raise ManifestInvalid(f"{path}: {exc}") from exc
    if truth.id != case_id:
        raise ManifestInvalid(f"{path}: id {truth.id} ≠ dossier {case_id}")
    return truth


def labels(case_ids: list[str] | None, root: Path) -> dict[str, str]:
    ids = (
        case_ids
        if case_ids is not None
        else [path.name for path in truth_root(root).iterdir() if path.is_dir()]
        if truth_root(root).exists()
        else []
    )
    return {case_id: load_truth(case_id, root).label.value for case_id in sorted(ids)}


def materialize_truth(case_id: str, stage: str, dest: Path, root: Path) -> Workspace:
    workspace = materialize(case_id, "after", dest, root)
    truth = load_truth(case_id, root)
    folder = truth_root(root) / case_id
    if stage == "fix":
        apply_patch(dest, folder / truth.fix_patch)
        copy_oracles(root, case_id, dest)
        return workspace
    if stage.startswith("sentinel:"):
        sentinel_id = stage.split(":", 1)[1]
        sentinel = next((item for item in truth.sentinels if item.id == sentinel_id), None)
        if sentinel is None:
            raise ManifestInvalid(f"sentinelle {sentinel_id} absente de {case_id}")
        apply_patch(dest, folder / sentinel.patch)
        return workspace
    raise ManifestInvalid(f"étape inconnue : {stage}")
