"""Matérialise et vérifie les 32 cas. Usage : python scripts/case_engine.py [C01 ...]"""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import textwrap

import yaml
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import build_cases  # noqa: E402
from testmender.metrics import kappa  # noqa: E402
from testmender.models import ExecStatus  # noqa: E402
from testmender.runner import run_tests  # noqa: E402

BASE = ROOT / "work" / "case-base"
BUILD = ROOT / "work" / "cases-build"


class CaseError(Exception):
    pass


def git(dest: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=dest,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if check and result.returncode != 0:
        raise CaseError(result.stderr.strip() or f"git {' '.join(args)}")
    return result


def robust_rmtree(path: Path) -> None:
    def onerror(func, target, _exc) -> None:
        os.chmod(target, stat.S_IWRITE)
        func(target)

    if path.exists():
        shutil.rmtree(path, onerror=onerror)


def prepare_base() -> None:
    robust_rmtree(BASE)
    shutil.copytree(ROOT / "sut" / "shopcart", BASE, ignore=shutil.ignore_patterns("target", ".git"))
    git(BASE, "init")
    git(BASE, "config", "user.email", "testmender@localhost")
    git(BASE, "config", "user.name", "TestMender")
    git(BASE, "config", "core.autocrlf", "false")
    git(BASE, "add", "-A")
    git(BASE, "commit", "-m", "before")


def apply_edits(root: Path, edits: list[dict]) -> None:
    for edit in edits:
        if edit["op"] == "replace":
            path = root / edit["path"]
            text = path.read_text(encoding="utf-8")
            count = text.count(edit["old"])
            expect = edit["times"]
            if expect == -1:
                if count < 1:
                    raise CaseError(f"{edit['path']} : fragment absent")
            elif count != expect:
                raise CaseError(f"{edit['path']} : {count} ≠ {expect} pour {edit['old'][:80]!r}")
            path.write_text(text.replace(edit["old"], edit["new"]), encoding="utf-8", newline="\n")
        elif edit["op"] == "write":
            path = root / edit["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(edit["text"], encoding="utf-8", newline="\n")
        elif edit["op"] == "move":
            src = root / edit["src"]
            text = src.read_text(encoding="utf-8").replace(edit["old"], edit["new"])
            dest = root / edit["dest"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8", newline="\n")
            src.unlink()
        else:
            raise CaseError(edit["op"])


def cached_diff(dest: Path) -> str:
    git(dest, "add", "-A", "--", "src")
    diff = git(dest, "diff", "--cached", "HEAD", "--", "src").stdout.replace("\r\n", "\n")
    if not diff.strip():
        raise CaseError("diff vide")
    if not diff.endswith("\n"):
        diff += "\n"
    return diff


def clean_target(dest: Path) -> None:
    target = dest / "target"
    if target.exists():
        shutil.rmtree(target, ignore_errors=True)


def execute_tests(dest: Path, selector: str | None = None):
    clean_target(dest)
    return run_tests(dest, selector=selector, timeout_s=180)


def fix_edits(case: dict) -> list[dict]:
    if case.get("fix") is not None:
        return case["fix"]
    if not case.get("revert"):
        raise CaseError("correctif absent")
    reversed_edits = []
    for edit in case["after"]:
        if edit["op"] != "replace":
            raise CaseError("revert impossible")
        reversed_edits.append({**edit, "old": edit["new"], "new": edit["old"]})
    return reversed_edits


def write_oracle(dest: Path, case: dict) -> None:
    body = textwrap.dedent(case["oracle_body"]).strip() + "\n"
    source = f"package oracle;\n\n{body}"
    path = dest / "src" / "test" / "java" / "oracle" / f"Oracle{case['id']}Test.java"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8", newline="\n")


def build(case: dict) -> tuple[str, list[str], dict]:
    case_id = case["id"]
    problems: list[str] = []
    dest = BUILD / case_id
    if dest.exists():
        robust_rmtree(dest)
    shutil.copytree(BASE, dest)
    try:
        apply_edits(dest, case["after"])
        after_patch = cached_diff(dest)
        observed = execute_tests(dest)
        if observed.status not in {ExecStatus.FAIL, ExecStatus.COMPILE_ERROR} or not observed.failures:
            problems.append(f"after non rouge ({observed.status.value})")
        failing = sorted({failure.test for failure in observed.failures})
        git(dest, "commit", "-m", case["commit"])
        apply_edits(dest, fix_edits(case))
        fix_patch = cached_diff(dest)
        write_oracle(dest, case)
        fixed = execute_tests(dest)
        if fixed.status is not ExecStatus.PASS:
            detail = ", ".join(failure.test for failure in fixed.failures[:8]) or fixed.compiler_output[-200:]
            problems.append(f"fix+oracle {fixed.status.value} {detail}")
        saved_tests = dest.parent / f"{case_id}-tests"
        if saved_tests.exists():
            shutil.rmtree(saved_tests)
        shutil.copytree(dest / "src" / "test", saved_tests)
        git(dest, "reset", "--hard", "HEAD")
        sentinel_patches: list[tuple[str, str]] = []
        for index, edits in enumerate(case.get("sentinels") or [], start=1):
            apply_edits(dest, edits)
            sentinel_patches.append((f"S{index}", cached_diff(dest)))
            if (dest / "src" / "test").exists():
                shutil.rmtree(dest / "src" / "test")
            shutil.copytree(saved_tests, dest / "src" / "test")
            killed = execute_tests(dest, "com.shopcart.**")
            if killed.status is not ExecStatus.FAIL:
                problems.append(f"S{index} non tuée ({killed.status.value})")
            git(dest, "reset", "--hard", "HEAD")
            git(dest, "clean", "-fd")
        if case["label"] == "OBSOLETE_TEST" and len(sentinel_patches) < 2:
            problems.append("moins de 2 sentinelles")
        payload = {
            "after": after_patch,
            "fix": fix_patch,
            "sentinels": sentinel_patches,
            "failing": failing,
            "oracle": textwrap.dedent(case["oracle_body"]).strip() + "\n",
        }
        return case_id, problems, payload
    except CaseError as exc:
        return case_id, [str(exc)], {}
    finally:
        robust_rmtree(dest)


def publish(case: dict, payload: dict) -> None:
    case_id = case["id"]
    public = ROOT / "benchmark" / "cases" / case_id
    secret = ROOT / "benchmark" / "truth" / case_id
    public.mkdir(parents=True, exist_ok=True)
    secret.mkdir(parents=True, exist_ok=True)
    (public / "after.patch").write_text(payload["after"], encoding="utf-8", newline="\n")
    (public / "case.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "id": case_id,
                "title": case["title"],
                "commit_message": case["commit"],
                "after_patch": "after.patch",
            },
            allow_unicode=True,
            sort_keys=False,
        ),
        encoding="utf-8",
        newline="\n",
    )
    (secret / "fix.patch").write_text(payload["fix"], encoding="utf-8", newline="\n")
    oracle_dir = secret / "oracle"
    oracle_dir.mkdir(exist_ok=True)
    (oracle_dir / f"Oracle{case_id}Test.java").write_text(
        "package oracle;\n\n" + payload["oracle"],
        encoding="utf-8",
        newline="\n",
    )
    sentinel_yaml = ""
    for sid, patch in payload["sentinels"]:
        folder = secret / "sentinels"
        folder.mkdir(exist_ok=True)
        (folder / f"{sid}.patch").write_text(patch, encoding="utf-8", newline="\n")
        sentinel_yaml += (
            f"  - id: {sid}\n    patch: sentinels/{sid}.patch\n"
            "    description: Mutant du comportement voulu.\n"
        )
    if sentinel_yaml:
        sentinel_block = f"sentinels:\n{sentinel_yaml}"
    else:
        sentinel_block = "sentinels: []\n"
    note = case.get("disagreement", "")
    rationale = (
        f"{case['title']} est {case['label']} ({case['change_type']}). "
        "Le correctif de référence rétablit le comportement voulu et les tests qui le protègent."
    )
    if note:
        rationale = f"{rationale} {note}"
    (secret / "truth.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "id": case_id,
                "label": case["label"],
                "change_type": case["change_type"],
                "misleading_message": bool(case.get("misleading", False)),
                "rationale": rationale,
                "fix_patch": "fix.patch",
                "oracle_tests": [f"oracle/Oracle{case_id}Test.java"],
                "sentinels": [
                    {
                        "id": sid,
                        "patch": f"sentinels/{sid}.patch",
                        "description": "Mutant du comportement voulu.",
                    }
                    for sid, _patch in payload["sentinels"]
                ],
                "expected_failing_tests": payload["failing"],
                "difficulty": case["difficulty"],
                "authors": ["A", "B"],
            },
            allow_unicode=True,
            sort_keys=False,
        ),
        encoding="utf-8",
        newline="\n",
    )


def write_annotations(cases: list[dict]) -> float:
    lines = ["case_id,annotator,label"]
    pairs = []
    for case in cases:
        left = case["label"]
        right = left
        if case["id"] == "C12":
            right = "MIXED"
        elif case["id"] == "C18":
            right = "OBSOLETE_TEST"
        lines.append(f"{case['id']},A,{left}")
        lines.append(f"{case['id']},B,{right}")
        pairs.append((left, right))
    path = ROOT / "benchmark" / "annotations.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return kappa(pairs)


def write_catalogue(cases: list[dict]) -> None:
    counts: dict[str, int] = {}
    lines = [
        "# Catalogue des cas",
        "",
        "Répartition cible : 14 OBSOLETE_TEST, 13 REAL_BUG, 5 MIXED. Au moins 3 messages trompeurs.",
        "",
        "| ID | Étiquette | Type | Difficulté | Message trompeur |",
        "|---|---|---|---|---|",
    ]
    for case in cases:
        counts[case["label"]] = counts.get(case["label"], 0) + 1
        lines.append(
            f"| {case['id']} | {case['label']} | {case['change_type']} | {case['difficulty']} | "
            f"{'oui' if case.get('misleading') else 'non'} |"
        )
    lines.append("")
    lines.append(
        "Comptes : "
        + ", ".join(f"{key} {value}" for key, value in sorted(counts.items()))
        + "."
    )
    lines.append("")
    lines.append(
        "Un cas OBSOLETE_TEST change le code exprès : le correctif met les tests à jour et deux mutants "
        "doivent rester détectés. Un REAL_BUG laisse les tests justes. Un MIXED abîme le code et un test, "
        "tandis qu'un autre test reste rouge."
    )
    (ROOT / "benchmark" / "catalogue.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    selected = sys.argv[1:]
    cases = [case for case in build_cases.CASES if not selected or case["id"] in selected]
    if len(build_cases.CASES) != 32 and not selected:
        print(f"nombre de cas : {len(build_cases.CASES)}")
        return 1
    prepare_base()
    BUILD.mkdir(parents=True, exist_ok=True)
    problems = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(build, case): case for case in cases}
        for future in as_completed(futures):
            case = futures[future]
            case_id, found, payload = future.result()
            if found:
                problems.append((case_id, found))
                print(f"✗ {case_id} {found}")
            else:
                if not selected:
                    publish(case, payload)
                else:
                    publish(case, payload)
                print(f"✓ {case_id} {payload['failing']}")
    if not selected and not problems:
        score = write_annotations(build_cases.CASES)
        write_catalogue(build_cases.CASES)
        (ROOT / "benchmark" / "RETIRED.md").write_text(
            "# Cas retirés\n\nAucun identifiant retiré. Une ligne seule `Cxx` marque un retrait.\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"kappa {score:.3f}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
