"""Validation du benchmark (S-04) et création de cas (S-02, S-03)."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from testmender.benchmark.groundtruth import load_truth, materialize_truth
from testmender.benchmark.materialize import PatchDoesNotApply, Workspace, materialize
from testmender.benchmark.public import CaseNotFound, list_case_ids, load_public, retired_ids
from testmender.models import ExecStatus
from testmender.runner import EnvironmentError, run_tests

_FORBIDDEN = re.compile(r"\b(bug|obsolete|regression|fix)\b", re.IGNORECASE)


@dataclass
class Check:
    case_id: str
    name: str
    ok: bool
    detail: str = ""


def validate_benchmark(root: Path, case_ids: list[str] | None = None, runner=None) -> list[Check]:
    run = runner or (lambda path, selector=None: run_tests(path, selector=selector, timeout_s=180))
    ids = case_ids or list_case_ids(root)
    checks: list[Check] = []
    if not ids:
        return checks
    base = Path(root) / "work" / "validate-base"
    before = materialize(ids[0], "before", base, root)
    base_exec = run(before.path, None)
    base_ok = base_exec.status is ExecStatus.PASS
    for case_id in ids:
        checks.append(Check(case_id, "base", base_ok, base_exec.status.value))
        try:
            _validate_one(root, case_id, run, checks)
        except (PatchDoesNotApply, CaseNotFound, EnvironmentError) as exc:
            checks.append(Check(case_id, "matériel", False, str(exc)[:300]))
    shutil.rmtree(base, ignore_errors=True)
    return checks


def _validate_one(root: Path, case_id: str, run, checks: list[Check]) -> None:
    public = load_public(case_id, root)
    truth = load_truth(case_id, root)
    neutral = True
    if not truth.misleading_message:
        blob = f"{public.title}\n{public.commit_message}"
        neutral = _FORBIDDEN.search(blob) is None
    checks.append(Check(case_id, "message neutre", neutral, public.commit_message[:80]))
    after_dir = root / "work" / f"validate-{case_id}-after"
    after = materialize(case_id, "after", after_dir, root)
    execution = run(after.path, None)
    observed = sorted(failure.test for failure in execution.failures)
    expected = sorted(truth.expected_failing_tests)
    red = execution.status in {ExecStatus.FAIL, ExecStatus.COMPILE_ERROR} and observed == expected
    checks.append(
        Check(
            case_id,
            "after rouge",
            red,
            f"attendu {expected} observé {observed} ({execution.status.value})",
        )
    )
    fix_dir = root / "work" / f"validate-{case_id}-fix"
    materialize_truth(case_id, "fix", fix_dir, root)
    fixed = run(fix_dir, None)
    checks.append(Check(case_id, "fix+oracles", fixed.status is ExecStatus.PASS, fixed.status.value))
    if truth.label.value == "OBSOLETE_TEST":
        reference_tests = _test_tree(fix_dir)
        enough = len(truth.sentinels) >= 2
        checks.append(Check(case_id, "sentinelles ≥ 2", enough, str(len(truth.sentinels))))
        for sentinel in truth.sentinels:
            killed = _sentinel_killed(root, case_id, sentinel.id, reference_tests, run)
            checks.append(Check(case_id, f"sentinelle {sentinel.id}", killed, sentinel.description[:80]))
    shutil.rmtree(after_dir, ignore_errors=True)
    shutil.rmtree(fix_dir, ignore_errors=True)


def _sentinel_killed(root: Path, case_id: str, sentinel_id: str, reference_tests: Path, run) -> bool:
    dest = root / "work" / f"validate-{case_id}-{sentinel_id}"
    try:
        materialize_truth(case_id, f"sentinel:{sentinel_id}", dest, root)
    except PatchDoesNotApply:
        return False
    target = dest / "src" / "test"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(reference_tests, target)
    execution = run(dest, "com.shopcart.**")
    ok = execution.status is ExecStatus.FAIL
    shutil.rmtree(dest, ignore_errors=True)
    return ok


def _test_tree(workspace: Path) -> Path:
    return workspace / "src" / "test"


class AuthoringError(Exception):
    pass


def case_new(case_id: str, root: Path) -> Path:
    if case_id in retired_ids(root):
        raise AuthoringError(f"{case_id} est retiré")
    if (root / "benchmark" / "cases" / case_id).exists() or (root / "work" / "cases" / case_id).exists():
        raise AuthoringError(f"{case_id} existe déjà")
    dest = root / "work" / "cases" / case_id
    materialize_blank(dest, root)
    return dest


def materialize_blank(dest: Path, root: Path) -> Workspace:
    from testmender.benchmark.materialize import _copy_sut, _git, _rev

    if dest.exists():
        shutil.rmtree(dest)
    _copy_sut(root / "sut" / "shopcart", dest)
    _git(dest, "init")
    _git(dest, "config", "user.email", "testmender@localhost")
    _git(dest, "config", "user.name", "TestMender")
    _git(dest, "config", "core.autocrlf", "false")
    _git(dest, "add", "-A")
    _git(dest, "commit", "-m", "before")
    sha = _rev(dest)
    return Workspace(dest, sha, sha)


def capture(case_id: str, stage: str, root: Path, commit_message: str | None = None) -> Path:
    work = root / "work" / "cases" / case_id
    if not work.exists():
        raise AuthoringError(f"dépôt de travail absent pour {case_id}")
    diff = subprocess.run(["git", "diff", "HEAD"], cwd=work, capture_output=True, text=True, check=False).stdout
    if not diff.strip():
        raise AuthoringError("Aucun changement à capturer")
    if _outside_src(diff):
        raise AuthoringError("Le diff touche des fichiers hors src/")
    if stage == "after":
        folder = root / "benchmark" / "cases" / case_id
        folder.mkdir(parents=True, exist_ok=True)
        patch = folder / "after.patch"
        patch.write_text(diff, encoding="utf-8", newline="\n")
        message = commit_message or "changement du cas"
        case = (
            f"schema_version: 1\nid: {case_id}\ntitle: {case_id}\ncommit_message: {message}\nafter_patch: after.patch\n"
        )
        (folder / "case.yaml").write_text(case, encoding="utf-8", newline="\n")
        subprocess.run(["git", "add", "-A"], cwd=work, check=False)
        subprocess.run(["git", "commit", "-m", message], cwd=work, check=False)
        return patch
    folder = root / "benchmark" / "truth" / case_id
    folder.mkdir(parents=True, exist_ok=True)
    if stage == "fix":
        target = folder / "fix.patch"
    elif stage.startswith("sentinel:"):
        target = folder / "sentinels" / f"{stage.split(':', 1)[1]}.patch"
        target.parent.mkdir(parents=True, exist_ok=True)
    else:
        raise AuthoringError(f"étape inconnue : {stage}")
    if target.exists():
        raise AuthoringError(f"{target.name} existe déjà, confirmation requise")
    target.write_text(diff, encoding="utf-8", newline="\n")
    return target


def _outside_src(diff: str) -> bool:
    for line in diff.splitlines():
        if line.startswith("diff --git"):
            parts = line.split()
            if len(parts) >= 4 and not parts[3].startswith("b/src/"):
                return True
    return False
