import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from pydantic import ValidationError

from testmender.benchmark.materialize import PatchDoesNotApply, Workspace, materialize
from testmender.benchmark.public import CaseNotFound, ManifestInvalid
from testmender.models import Truth


def load_truth(case_id: str) -> Truth:
    if not re.fullmatch(r"C[0-9]{2}", case_id):
        raise CaseNotFound(f"Identifiant de cas invalide : {case_id}")

    path = Path.cwd() / "benchmark" / "truth" / case_id / "truth.yaml"
    if path.resolve() != path:
        raise ManifestInvalid(f"Emplacement du corrigé invalide pour {case_id}.")

    try:
        content = path.read_text(encoding="utf-8")
        truth = Truth.model_validate(yaml.safe_load(content))
    except FileNotFoundError:
        raise CaseNotFound(f"Corrigé introuvable pour {case_id}.") from None
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError):
        raise ManifestInvalid(f"Corrigé illisible ou invalide pour {case_id}.") from None

    if truth.id != case_id:
        raise ManifestInvalid("L’identifiant du corrigé diffère du cas demandé.")

    return truth


def materialize_truth(case_id: str, stage: str, dest: Path) -> Workspace:
    truth = load_truth(case_id)

    if stage == "fix":
        patch_name = truth.fix_patch
    elif stage.startswith("sentinel:"):
        sentinel_id = stage.removeprefix("sentinel:")
        matches = [s.patch for s in truth.sentinels if s.id == sentinel_id]
        if len(matches) != 1:
            raise ManifestInvalid(f"Sentinelle inconnue ou ambiguë pour {case_id}.")
        patch_name = matches[0]
    else:
        raise ValueError("Le stage doit être 'fix' ou 'sentinel:<id>'.")

    case_dir = Path.cwd() / "benchmark" / "truth" / case_id
    patch_path = (case_dir / patch_name).resolve()
    if not patch_path.is_relative_to(case_dir) or not patch_path.is_file():
        raise ManifestInvalid(f"Patch privé absent ou hors du dossier de {case_id}.")

    dest = Path(dest).resolve()
    if dest.exists():
        raise FileExistsError(f"La destination existe déjà : {dest}")
    for protected in (Path.cwd() / "sut", Path.cwd() / "benchmark"):
        if dest.is_relative_to(protected.resolve()):
            raise ValueError("Choisissez une destination en dehors de sut et benchmark.")

    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        repo = Path(temp) / "workspace"
        materialize(case_id, "after", repo)

        result = subprocess.run(
            ["git", "-C", str(repo), "apply", "--index", str(patch_path)],
            capture_output=True,
        )
        if result.returncode != 0:
            raise PatchDoesNotApply(f"Le patch {stage} ne s’applique pas au cas {case_id}.")

        repo.rename(dest)

    return Workspace(path=dest, stage=stage)
