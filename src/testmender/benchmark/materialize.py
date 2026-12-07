import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from testmender.benchmark.public import load_public


@dataclass(frozen=True)
class Workspace:
    path: Path
    stage: str


class PatchDoesNotApply(Exception):
    """Le patch du cas ne peut pas être appliqué à ShopCart."""


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
    )


def materialize(case_id: str, stage: str, dest: Path) -> Workspace:
    if stage not in ("before", "after"):
        raise ValueError("Le stage doit être 'before' ou 'after'.")

    case = load_public(case_id)
    source = (Path.cwd() / "sut" / "shopcart").resolve()
    dest = Path(dest).resolve()

    if dest.is_relative_to(source):
        raise ValueError("La destination doit être en dehors de ShopCart.")
    if dest.exists():
        raise FileExistsError(f"La destination existe déjà : {dest}")

    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        repo = Path(temp) / "repo"
        create_base_repository(source, repo)

        patch_file = Path(temp) / "after.patch"
        patch_file.write_bytes(case.after_patch.encode("utf-8"))
        try:
            _git(repo, "apply", "--index", str(patch_file))
        except subprocess.CalledProcessError as error:
            detail = error.stderr.decode("utf-8", errors="replace").strip()
            raise PatchDoesNotApply(f"{case_id} : {detail}") from error

        _git(repo, "commit", "-m", case.commit_message)
        _git(repo, "tag", "after")
        _git(repo, "checkout", "--quiet", "--detach", stage)
        repo.rename(dest)

    return Workspace(path=dest, stage=stage)


def create_base_repository(source: Path, repo: Path) -> None:
    shutil.copytree(source, repo, ignore=shutil.ignore_patterns(".git", "target"))

    _git(repo, "init", "--quiet")
    _git(repo, "config", "user.name", "TestMender")
    _git(repo, "config", "user.email", "testmender@localhost")
    _git(repo, "config", "core.autocrlf", "false")
    _git(repo, "config", "commit.gpgSign", "false")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "before")
    _git(repo, "tag", "before")
