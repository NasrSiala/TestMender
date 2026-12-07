"""Dépôt Git temporaire : commit before, puis after.patch."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from testmender.benchmark.public import load_public


class PatchDoesNotApply(Exception):
    pass


@dataclass
class Workspace:
    path: Path
    before_sha: str
    after_sha: str


def _remove(path: Path) -> None:
    def onerror(func, target, _exc) -> None:
        import os
        import stat

        os.chmod(target, stat.S_IWRITE)
        func(target)

    if path.exists():
        shutil.rmtree(path, onerror=onerror)


def materialize(case_id: str, stage: str, dest: Path, root: Path) -> Workspace:
    if stage not in {"before", "after"}:
        raise ValueError(f"étape publique inconnue : {stage}")
    case = load_public(case_id, root)
    destination = Path(dest)
    _remove(destination)
    _copy_sut(root / "sut" / "shopcart", destination)
    _git(destination, "init")
    _git(destination, "config", "user.email", "testmender@localhost")
    _git(destination, "config", "user.name", "TestMender")
    _git(destination, "config", "core.autocrlf", "false")
    _git(destination, "add", "-A")
    _git(destination, "commit", "-m", "before")
    before = _rev(destination)
    if stage == "before":
        return Workspace(destination, before, before)
    apply_patch(destination, root / "benchmark" / "cases" / case_id / case.after_patch)
    _git(destination, "add", "-A")
    _git(destination, "commit", "-m", case.commit_message)
    after = _rev(destination)
    return Workspace(destination, before, after)


def apply_patch(dest: Path, patch: Path) -> None:
    if not patch.exists():
        raise PatchDoesNotApply(f"patch absent : {patch}")
    result = subprocess.run(
        ["git", "apply", "--whitespace=nowarn", str(Path(patch).resolve())],
        cwd=dest,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise PatchDoesNotApply(result.stderr.strip() or result.stdout.strip())


def copy_oracles(root: Path, case_id: str, dest: Path) -> None:
    source = root / "benchmark" / "truth" / case_id / "oracle"
    if not source.exists():
        return
    for java in source.glob("*.java"):
        text = java.read_text(encoding="utf-8")
        if "package oracle;" in text:
            target = dest / "src" / "test" / "java" / "oracle" / java.name
        else:
            target = dest / "src" / "test" / "java" / java.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")


def diff_main(workspace: Workspace) -> str:
    result = subprocess.run(
        ["git", "diff", workspace.before_sha, workspace.after_sha, "--", "src/main"],
        cwd=workspace.path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return result.stdout


def _copy_sut(source: Path, destination: Path) -> None:
    shutil.copytree(
        source,
        destination,
        ignore=shutil.ignore_patterns("target", ".git", ".idea"),
    )


def _git(dest: Path, *args: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=dest,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise PatchDoesNotApply(result.stderr.strip() or f"git {' '.join(args)} a échoué")
    return result


def _rev(dest: Path) -> str:
    return _git(dest, "rev-parse", "HEAD").stdout.strip()
