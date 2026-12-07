import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from testmender.benchmark.materialize import create_base_repository
from testmender.benchmark.public import load_public
from testmender.models import Case


def new_case(case_id: str) -> Path:
    if not re.fullmatch(r"C[0-9]{2}", case_id):
        raise ValueError("L’identifiant doit avoir la forme C01.")

    root = Path.cwd()
    workspace = root / "work" / "cases" / case_id
    public_case = root / "benchmark" / "cases" / case_id
    if workspace.exists() or public_case.exists():
        raise FileExistsError(f"{case_id} existe déjà.")

    retired = root / "benchmark" / "RETIRED.md"
    if retired.is_file() and re.search(rf"\b{case_id}\b", retired.read_text(encoding="utf-8")):
        raise ValueError(f"{case_id} est retiré.")

    workspace.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=workspace.parent) as temp:
        repo = Path(temp) / "repo"
        create_base_repository(root / "sut" / "shopcart", repo)
        repo.rename(workspace)

    return workspace


def capture_after(case_id: str, message: str, *, overwrite: bool = False) -> Path:
    if not re.fullmatch(r"C[0-9]{2}", case_id):
        raise ValueError("L’identifiant doit avoir la forme C01.")

    manifest = Case(id=case_id, title=case_id, commit_message=message)
    workspace = Path.cwd() / "work" / "cases" / case_id
    destination = Path.cwd() / "benchmark" / "cases" / case_id

    if not (workspace / ".git").is_dir():
        raise FileNotFoundError(f"Dépôt de travail introuvable pour {case_id}.")
    replacing = destination.exists()
    if replacing and not overwrite:
        raise FileExistsError(f"{case_id} possède déjà une capture.")
    if replacing:
        load_public(case_id)
        metadata = destination / "case.yaml"
        fields = yaml.safe_load(metadata.read_text(encoding="utf-8"))
        fields["commit_message"] = message
        manifest = Case.model_validate(fields)
        target = destination / manifest.after_patch
        if target.resolve() != target or metadata.resolve() != metadata:
            raise ValueError("Emplacement de la capture invalide.")

    patch = _workspace_diff(workspace)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        case_dir = Path(temp) / case_id
        case_dir.mkdir()
        pending_patch = case_dir / "pending.patch" if replacing else case_dir / manifest.after_patch
        pending_patch.write_bytes(patch)
        (case_dir / "case.yaml").write_text(
            yaml.safe_dump(manifest.model_dump(), allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        if replacing:
            lock = destination / ".capture-after.lock"
            try:
                lock.touch(exist_ok=False)
            except FileExistsError:
                raise ValueError(f"Capture déjà en cours pour {case_id}.") from None
            try:
                backup = Path(temp) / "previous.patch"
                backup.write_bytes(target.read_bytes())
                pending_patch.replace(target)
                try:
                    (case_dir / "case.yaml").replace(metadata)
                except OSError:
                    backup.replace(target)
                    raise
            finally:
                lock.unlink()
        else:
            case_dir.rename(destination)

    return destination / manifest.after_patch


def _workspace_diff(
    workspace: Path,
    after_patch: str | None = None,
    *,
    production_only: bool = False,
) -> bytes:
    with TemporaryDirectory() as temp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(temp) / "index"))

        def git(*args: str) -> bytes:
            result = subprocess.run(
                ["git", *args],
                cwd=workspace,
                env=env,
                capture_output=True,
                check=True,
            )
            return result.stdout

        git("read-tree", "before")
        base = "before"

        if after_patch is not None:
            patch_file = Path(temp) / "after.patch"
            patch_file.write_bytes(after_patch.encode("utf-8"))
            try:
                git("apply", "--cached", str(patch_file))
            except subprocess.CalledProcessError:
                raise ValueError("Le patch after ne s’applique pas à la base.") from None
            base = git("write-tree").decode("ascii").strip()

        git("add", "-A", "--", ".", ":(exclude)target")

        paths = git("diff", "--cached", "--no-renames", "--name-only", "-z", base)
        if any(path and not path.startswith(b"src/") for path in paths.split(b"\0")):
            raise ValueError("Le diff touche des fichiers hors src/.")

        scope = ["--", "src/main/java"] if production_only else []
        patch = git("diff", "--cached", "--no-color", "--no-ext-diff", base, *scope)
        if not patch:
            raise ValueError("Aucun changement à capturer.")

        return patch


def capture_fix(case_id: str, *, overwrite: bool = False) -> Path:
    return capture_private(case_id, "fix", overwrite=overwrite)


def capture_private(case_id: str, stage: str, *, overwrite: bool = False) -> Path:
    if stage == "fix":
        relative_path = Path("fix.patch")
    elif re.fullmatch(r"sentinel:S[0-9]+", stage):
        sentinel_id = stage.removeprefix("sentinel:")
        relative_path = Path("sentinels") / f"{sentinel_id}.patch"
    else:
        raise ValueError("Étape attendue : fix ou sentinel:S1.")

    case = load_public(case_id)
    workspace = Path.cwd() / "work" / "cases" / case_id

    if not (workspace / ".git").is_dir():
        raise FileNotFoundError(f"Dépôt de travail introuvable pour {case_id}.")

    destination = Path.cwd() / "benchmark" / "truth" / case_id / relative_path
    if destination.resolve() != destination:
        raise ValueError("Emplacement du corrigé invalide.")
    if destination.exists() and not overwrite:
        raise FileExistsError(f"Une capture {stage} existe déjà pour {case_id}.")

    patch = _workspace_diff(workspace, case.after_patch, production_only=stage != "fix")

    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        pending = Path(temp) / relative_path.name
        pending.write_bytes(patch)
        if overwrite:
            pending.replace(destination)
        else:
            os.link(pending, destination)

    return destination


def capture_summary(patch_path: Path) -> str:
    """Résume les compteurs Git du patch sans afficher les changements."""
    result = subprocess.run(
        ["git", "apply", "--numstat", "-z", "--", str(patch_path.resolve())],
        check=True,
        capture_output=True,
    )
    files = added = removed = 0
    for entry in result.stdout.rstrip(b"\0").split(b"\0"):
        if entry:
            additions, deletions, _ = entry.split(b"\t", 2)
            files += 1
            if additions != b"-":
                added += int(additions)
                removed += int(deletions)
    unit = "fichier" if files == 1 else "fichiers"
    return f"{files} {unit}, +{added} / -{removed} lignes"
