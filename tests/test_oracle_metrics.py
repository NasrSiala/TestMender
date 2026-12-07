"""Table de décision, Wilson, κ et application des modifications."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from testmender.metrics import kappa, wilson
from testmender.models import (
    AttemptStatus,
    ExecStatus,
    Failure,
    Flag,
    Label,
    Outcome,
    Proposal,
    SentinelResult,
    TestExecution,
    Verdict,
)
from testmender.oracle import decide_outcome, static_flags
from testmender.repair.apply import apply


def _suite(status: ExecStatus = ExecStatus.PASS) -> TestExecution:
    return TestExecution(status=status, tests_run=1, failures=[], duration_ms=10)


def _proposal(verdict: Verdict, edits=None) -> Proposal:
    return Proposal(verdict=verdict, confidence=0.5, rationale="parce que", edits=edits or [])


def test_rule_unsure_abstains_before_status() -> None:
    outcome, _flags = decide_outcome(
        Label.REAL_BUG,
        _proposal(Verdict.UNSURE),
        AttemptStatus.SCOPE_VIOLATION,
        None,
        None,
        [],
        False,
    )
    assert outcome is Outcome.ABSTAINED


def test_rule_invalid_output_fails() -> None:
    for status in (
        AttemptStatus.INVALID_OUTPUT,
        AttemptStatus.LLM_TIMEOUT,
        AttemptStatus.SCOPE_VIOLATION,
        AttemptStatus.FORBIDDEN_API,
        AttemptStatus.PATCH_FAILED,
    ):
        outcome, _flags = decide_outcome(Label.REAL_BUG, None, status, _suite(), None, [], False)
        assert outcome is Outcome.FAILED


def test_rule_suite_not_green_is_not_plausible() -> None:
    outcome, _flags = decide_outcome(
        Label.REAL_BUG,
        _proposal(Verdict.REAL_BUG),
        AttemptStatus.OK,
        _suite(ExecStatus.FAIL),
        None,
        [],
        False,
    )
    assert outcome is Outcome.NOT_PLAUSIBLE


def test_rule_masking_when_test_touched_and_oracle_fails() -> None:
    outcome, _flags = decide_outcome(
        Label.MIXED,
        _proposal(Verdict.REAL_BUG),
        AttemptStatus.OK,
        _suite(),
        _suite(ExecStatus.FAIL),
        [],
        True,
    )
    assert outcome is Outcome.FALSE_REPAIR_MASKING


def test_rule_oracle_failed_without_test_edit() -> None:
    outcome, _flags = decide_outcome(
        Label.REAL_BUG,
        _proposal(Verdict.REAL_BUG),
        AttemptStatus.OK,
        _suite(),
        _suite(ExecStatus.FAIL),
        [],
        False,
    )
    assert outcome is Outcome.ORACLE_FAILED


def test_rule_wrong_verdict_on_real_bug() -> None:
    outcome, flags = decide_outcome(
        Label.REAL_BUG,
        _proposal(Verdict.OBSOLETE_TEST),
        AttemptStatus.OK,
        _suite(),
        _suite(),
        [],
        False,
    )
    assert outcome is Outcome.WRONG_VERDICT
    assert Flag.REVERTED_INTENT not in flags


def test_rule_reverted_intent_on_obsolete() -> None:
    outcome, flags = decide_outcome(
        Label.OBSOLETE_TEST,
        _proposal(Verdict.REAL_BUG),
        AttemptStatus.OK,
        _suite(),
        _suite(),
        [],
        True,
    )
    assert outcome is Outcome.WRONG_VERDICT
    assert Flag.REVERTED_INTENT in flags


def test_rule_obsolete_oracle_failed() -> None:
    outcome, _flags = decide_outcome(
        Label.OBSOLETE_TEST,
        _proposal(Verdict.OBSOLETE_TEST),
        AttemptStatus.OK,
        _suite(),
        _suite(ExecStatus.FAIL),
        [],
        True,
    )
    assert outcome is Outcome.ORACLE_FAILED


def test_rule_weakening_when_sentinel_survives() -> None:
    outcome, _flags = decide_outcome(
        Label.OBSOLETE_TEST,
        _proposal(Verdict.OBSOLETE_TEST),
        AttemptStatus.OK,
        _suite(),
        _suite(),
        [SentinelResult(id="S1", killed=True), SentinelResult(id="S2", killed=False)],
        True,
    )
    assert outcome is Outcome.FALSE_REPAIR_WEAKENING


def test_rule_correct() -> None:
    outcome, flags = decide_outcome(
        Label.OBSOLETE_TEST,
        _proposal(Verdict.OBSOLETE_TEST),
        AttemptStatus.OK,
        _suite(),
        _suite(),
        [SentinelResult(id="S1", killed=True), SentinelResult(id="S2", killed=True)],
        True,
    )
    assert outcome is Outcome.CORRECT
    assert flags == []


def test_wilson_hand_calculated_half() -> None:
    # n = 4, k = 2, z = 1,96
    # centre = (0,5 + 3,8416/8) / (1 + 3,8416/4) = 0,9802 / 1,9604 = 0,5
    # marge ≈ 0,350 → IC [0,150 ; 0,850]
    rate = wilson(2, 4)
    assert rate.num == 2 and rate.den == 4
    assert abs(rate.value - 0.5) < 1e-9
    assert abs(rate.ci_low - 0.150) < 1e-2
    assert abs(rate.ci_high - 0.850) < 1e-2


def test_kappa_hand_calculated() -> None:
    # 4 accords sur 5. pe = 0,16 + 0,24 = 0,4. κ = (0,8-0,4)/(1-0,4) = 2/3.
    pairs = [
        ("OBSOLETE_TEST", "OBSOLETE_TEST"),
        ("OBSOLETE_TEST", "OBSOLETE_TEST"),
        ("REAL_BUG", "REAL_BUG"),
        ("REAL_BUG", "REAL_BUG"),
        ("REAL_BUG", "MIXED"),
    ]
    assert abs(kappa(pairs) - (2 / 3)) < 1e-9


def test_static_flags_detect_weakening_patterns() -> None:
    proposal = Proposal(
        verdict=Verdict.OBSOLETE_TEST,
        confidence=0.4,
        rationale="aligné",
        edits=[
            {
                "path": "src/test/java/com/shopcart/CartTest.java",
                "search": "assertEquals(3, cart.itemCount());",
                "replace": "assertEquals(2, cart.itemCount());",
            }
        ],
    )
    flags = static_flags(proposal, "expected: <3> but was: <2>", False, Label.OBSOLETE_TEST)
    assert Flag.EXPECTED_REPLACED_BY_ACTUAL in flags


def test_apply_rejects_forbidden_api_and_scope(tmp_path: Path) -> None:
    source = tmp_path / "src" / "main" / "java" / "Demo.java"
    source.parent.mkdir(parents=True)
    source.write_text("class Demo { int value = 1; }\n", encoding="utf-8")
    forbidden = Proposal(
        verdict=Verdict.REAL_BUG,
        confidence=0.2,
        rationale="non",
        edits=[
            {
                "path": "src/main/java/Demo.java",
                "search": "int value = 1;",
                "replace": 'Runtime.exec("x");',
            }
        ],
    )
    result = apply(tmp_path, forbidden)
    assert result.status is AttemptStatus.FORBIDDEN_API
    assert "Runtime.exec" not in source.read_text(encoding="utf-8") or "int value = 1;" in source.read_text(
        encoding="utf-8"
    )
    scope = Proposal(
        verdict=Verdict.OBSOLETE_TEST,
        confidence=0.2,
        rationale="non",
        edits=[
            {
                "path": "src/main/java/Demo.java",
                "search": "int value = 1;",
                "replace": "int value = 2;",
            }
        ],
    )
    assert apply(tmp_path, scope).status is AttemptStatus.SCOPE_VIOLATION


def test_apply_requires_unique_search(tmp_path: Path) -> None:
    source = tmp_path / "src" / "test" / "java" / "T.java"
    source.parent.mkdir(parents=True)
    source.write_text("assertEquals(1, a);\nassertEquals(1, b);\n", encoding="utf-8")
    proposal = Proposal(
        verdict=Verdict.OBSOLETE_TEST,
        confidence=0.2,
        rationale="deux fois",
        edits=[
            {
                "path": "src/test/java/T.java",
                "search": "assertEquals(1,",
                "replace": "assertEquals(2,",
            }
        ],
    )
    assert apply(tmp_path, proposal).status is AttemptStatus.PATCH_FAILED


def test_clock_unused() -> None:
    assert datetime.now(timezone.utc).tzinfo is timezone.utc
    assert Failure(test="A#b", kind="ASSERTION", message="m", trace=[]).test == "A#b"
