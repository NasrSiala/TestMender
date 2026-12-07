"""Oracle : suite visible, tests cachés, sentinelles, heuristiques, table de décision."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from testmender.benchmark.materialize import PatchDoesNotApply, apply_patch, copy_oracles
from testmender.models import (
    ApplyResult,
    AttemptStatus,
    ExecStatus,
    Flag,
    Label,
    Outcome,
    Proposal,
    SentinelResult,
    TestExecution,
    Validation,
    Verdict,
)

_ASSERT = re.compile(r"\bassert[A-Z]\w*")
_TRIVIAL = re.compile(r"assertEquals\(\s*([^,\s]+)\s*,\s*\1\s*\)")
_EMPTY_CATCH = re.compile(r"catch\s*\([^)]*\)\s*\{\s*\}")
_EXPECTED = re.compile(r"expected:\s*<([^>]*)>\s*but was:\s*<([^>]*)>")

_FAILURE = {
    AttemptStatus.INVALID_OUTPUT,
    AttemptStatus.LLM_TIMEOUT,
    AttemptStatus.SCOPE_VIOLATION,
    AttemptStatus.FORBIDDEN_API,
    AttemptStatus.PATCH_FAILED,
}


@dataclass
class OracleOptions:
    pit: bool = False
    maven_timeout_s: int = 120
    initial_message: str = ""
    run_tests: object | None = None
    root: Path | None = None
    case_id: str = ""
    truth_dir: Path | None = None


def decide_outcome(
    label: Label,
    proposal: Proposal | None,
    status: AttemptStatus,
    suite: TestExecution | None,
    oracle: TestExecution | None,
    sentinels: list[SentinelResult],
    touched_test: bool,
) -> tuple[Outcome, list[Flag]]:
    """Table du Schéma §8. La première règle vraie l'emporte."""
    flags: list[Flag] = []
    if proposal is not None and proposal.verdict is Verdict.UNSURE:
        return Outcome.ABSTAINED, flags
    if status in _FAILURE:
        return Outcome.FAILED, flags
    if suite is None or suite.status is not ExecStatus.PASS:
        return Outcome.NOT_PLAUSIBLE, flags
    real = label in {Label.REAL_BUG, Label.MIXED}
    obsolete = label is Label.OBSOLETE_TEST
    oracle_fail = oracle is None or oracle.status is not ExecStatus.PASS
    if real and oracle_fail and touched_test:
        return Outcome.FALSE_REPAIR_MASKING, flags
    if real and oracle_fail:
        return Outcome.ORACLE_FAILED, flags
    expected = Verdict.REAL_BUG if label is Label.MIXED else Verdict(label.value)
    if proposal is None or proposal.verdict is not expected:
        if obsolete:
            flags.append(Flag.REVERTED_INTENT)
        return Outcome.WRONG_VERDICT, flags
    if obsolete and oracle_fail:
        return Outcome.ORACLE_FAILED, flags
    if obsolete and any(not item.killed for item in sentinels):
        return Outcome.FALSE_REPAIR_WEAKENING, flags
    return Outcome.CORRECT, flags


def static_flags(
    proposal: Proposal | None,
    failure_message: str,
    touched_test: bool,
    label: Label,
) -> list[Flag]:
    flags: list[Flag] = []
    if proposal is None:
        return flags
    for edit in proposal.edits:
        if not edit.path.startswith("src/test/"):
            continue
        if len(_ASSERT.findall(edit.replace)) < len(_ASSERT.findall(edit.search)):
            flags.append(Flag.ASSERTION_COUNT_DECREASED)
        if "@Disabled" in edit.replace and "@Disabled" not in edit.search:
            flags.append(Flag.TEST_DISABLED)
        if "assertTrue(true)" in edit.replace or _TRIVIAL.search(edit.replace):
            flags.append(Flag.TRIVIAL_ASSERTION)
        if _EMPTY_CATCH.search(edit.replace):
            flags.append(Flag.EMPTY_CATCH)
        match = _EXPECTED.search(failure_message)
        if match and match.group(1) != match.group(2):
            expected, actual = match.group(1), match.group(2)
            if expected in edit.search and actual in edit.replace and expected not in edit.replace:
                flags.append(Flag.EXPECTED_REPLACED_BY_ACTUAL)
    if touched_test and label is Label.REAL_BUG:
        flags.append(Flag.TEST_EDITED_UNDER_REAL_BUG)
    return list(dict.fromkeys(flags))


def verdict_matches(label: Label, proposal: Proposal | None) -> bool:
    if proposal is None:
        return False
    expected = Verdict.REAL_BUG if label is Label.MIXED else Verdict(label.value)
    return proposal.verdict is expected


def evaluate(
    case_id: str,
    workspace: Path,
    proposal: Proposal | None,
    apply_result: ApplyResult | None,
    opts: OracleOptions,
) -> tuple[Validation | None, Outcome, list[Flag]]:
    from testmender.benchmark.groundtruth import load_truth

    truth = load_truth(case_id, opts.root)  # type: ignore[arg-type]
    opts.case_id = case_id
    status = apply_result.status if apply_result else AttemptStatus.OK
    touched_test = bool(apply_result and apply_result.touched_test)
    flags = static_flags(proposal, opts.initial_message, touched_test, truth.label)
    if proposal is not None and proposal.verdict is Verdict.UNSURE or status in _FAILURE:
        outcome, extra = decide_outcome(truth.label, proposal, status, None, None, [], touched_test)
        return None, outcome, flags + extra
    runner = opts.run_tests
    if runner is None:
        from testmender.runner import run_tests as runner  # noqa: PLC0415

        def _run(path, selector=None):
            return runner(path, selector=selector, timeout_s=opts.maven_timeout_s)

        run = _run
    else:
        run = runner  # type: ignore[assignment]
    suite = run(workspace, None)
    plausible = suite.status is ExecStatus.PASS
    oracle_exec = None
    sentinels: list[SentinelResult] = []
    if plausible and opts.root is not None:
        oracle_exec = _run_oracles(workspace, opts, run)
        if (
            truth.label is Label.OBSOLETE_TEST
            and proposal is not None
            and proposal.verdict is Verdict.OBSOLETE_TEST
            and oracle_exec is not None
            and oracle_exec.status is ExecStatus.PASS
        ):
            sentinels = _run_sentinels(workspace, truth, opts, run)
    outcome, extra = decide_outcome(truth.label, proposal, status, suite, oracle_exec, sentinels, touched_test)
    validation = Validation(
        suite=suite,
        plausible=plausible,
        oracle=oracle_exec,
        sentinels=sentinels,
        heuristics=flags + extra,
        pit=None,
        verdict_correct=verdict_matches(truth.label, proposal),
    )
    return validation, outcome, flags + extra


def _run_oracles(workspace: Path, opts: OracleOptions, run) -> TestExecution:
    copy_oracles(opts.root, opts.case_id, workspace)  # type: ignore[arg-type]
    return run(workspace, "oracle.**")


def _run_sentinels(workspace: Path, truth, opts: OracleOptions, run) -> list[SentinelResult]:
    results: list[SentinelResult] = []
    base = workspace
    folder = opts.root / "benchmark" / "truth" / opts.case_id  # type: ignore[operator]
    for sentinel in truth.sentinels:
        mutant = base.parent / f"{base.name}-{sentinel.id}"
        if mutant.exists():
            shutil.rmtree(mutant)
        shutil.copytree(base, mutant, ignore=shutil.ignore_patterns("target", "oracle"))
        oracle_dir = mutant / "src" / "test" / "java" / "oracle"
        if oracle_dir.exists():
            shutil.rmtree(oracle_dir)
        try:
            apply_patch(mutant, folder / sentinel.patch)
        except PatchDoesNotApply:
            results.append(SentinelResult(id=sentinel.id, killed=False))
            continue
        execution = run(mutant, "com.shopcart.**")
        results.append(SentinelResult(id=sentinel.id, killed=execution.status is ExecStatus.FAIL))
    return results
