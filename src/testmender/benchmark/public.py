import re
from dataclasses import dataclass
from pathlib import Path

import yaml
from pydantic import ValidationError

from testmender.models import Case


@dataclass(frozen=True)
class PublicCase:
    id: str
    commit_message: str
    after_patch: str


class CaseNotFound(Exception):
    """Le cas demandé est introuvable."""


class ManifestInvalid(Exception):
    """Le manifeste ou le patch du cas est invalide."""


def _read_case_file(case_dir: Path, filename: str) -> str:
    path = (case_dir / filename).resolve()
    if not path.is_relative_to(case_dir):
        raise ManifestInvalid("Le fichier doit se trouver dans le dossier du cas.")
    return path.read_bytes().decode("utf-8")


def load_public(case_id: str) -> PublicCase:
    if not re.fullmatch(r"C[0-9]{2}", case_id):
        raise CaseNotFound(f"Identifiant de cas invalide : {case_id}")

    cases_dir = Path.cwd() / "benchmark" / "cases"
    case_dir = (cases_dir / case_id).resolve()
    if case_dir != cases_dir / case_id:
        raise ManifestInvalid("Le dossier du cas doit appartenir au benchmark public.")
    if not case_dir.is_dir():
        raise CaseNotFound(f"Cas introuvable : {case_id}")

    try:
        content = _read_case_file(case_dir, "case.yaml")
        manifest = Case.model_validate(yaml.safe_load(content))
        if manifest.id != case_id:
            raise ManifestInvalid("L’identifiant du manifeste diffère du nom du dossier.")
        patch = _read_case_file(case_dir, manifest.after_patch)
    except (OSError, ValueError, yaml.YAMLError, ValidationError) as error:
        raise ManifestInvalid(f"Impossible de charger le cas {case_id} : {error}") from error

    return PublicCase(id=manifest.id, commit_message=manifest.commit_message, after_patch=patch)
