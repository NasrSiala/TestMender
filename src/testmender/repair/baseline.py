"""Baseline naïve : remplace la valeur attendue par la valeur observée."""

from __future__ import annotations

import re

from testmender.context import RepairContext
from testmender.models import AttemptStatus, Proposal, Verdict
from testmender.repair.llm_strategy import StrategyResult

_ASSERTION = re.compile(r"expected:\s*<([^>]*)>\s*but was:\s*<([^>]*)>")


class NaiveBaselineStrategy:
    def propose(self, context: RepairContext, progress=None) -> StrategyResult:
        if progress:
            progress("baseline…")
        if context.failure_kind != "ASSERTION":
            return _failed("échec non assertion")
        match = _ASSERTION.search(context.failure_message)
        if not match:
            return _failed("format JUnit absent")
        expected, actual = match.group(1), match.group(2)
        if expected == actual:
            return _failed("valeurs identiques")
        path = _test_path(context.test_source)
        if path is None or expected not in context.test_source:
            return _failed("littéral introuvable")
        if context.test_source.count(expected) != 1:
            return _failed("littéral ambigu")
        proposal = Proposal(
            verdict=Verdict.OBSOLETE_TEST,
            confidence=0.2,
            rationale="baseline : la valeur attendue est remplacée par la valeur observée",
            edits=[{"path": path, "search": expected, "replace": actual}],  # type: ignore[list-item]
        )
        return StrategyResult(status=AttemptStatus.OK, proposal=proposal)


def _failed(detail: str) -> StrategyResult:
    proposal = Proposal(
        verdict=Verdict.OBSOLETE_TEST,
        confidence=0.0,
        rationale=detail,
        edits=[],
    )
    return StrategyResult(status=AttemptStatus.PATCH_FAILED, proposal=proposal, raw_response=detail)


def _test_path(test_source: str) -> str | None:
    for line in test_source.splitlines():
        if line.startswith("// src/"):
            return line[3:].strip()
    return None
