"""Agrégations : Wilson, matrice, F1, κ, coûts. Aucune dépendance vers llm ou runner."""

from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

from testmender.benchmark.groundtruth import labels as truth_labels
from testmender.models import (
    Attempt,
    Label,
    LlmCall,
    MaPolicy,
    MetricSet,
    Outcome,
    Rate,
    Strategy,
    Verdict,
)
from testmender.store import read_jsonl

_Z = 1.96
_LABELS = (Label.OBSOLETE_TEST.value, Label.REAL_BUG.value, Label.MIXED.value)
_VERDICTS = (Verdict.OBSOLETE_TEST.value, Verdict.REAL_BUG.value, Verdict.UNSURE.value)
_FR = {Outcome.FALSE_REPAIR_MASKING, Outcome.FALSE_REPAIR_WEAKENING}


def wilson(num: int, den: int, z: float = _Z) -> Rate:
    if den <= 0:
        return Rate(value=0.0, ci_low=0.0, ci_high=0.0, num=0, den=0)
    p = num / den
    z2 = z * z
    denom = 1 + z2 / den
    center = (p + z2 / (2 * den)) / denom
    margin = z * math.sqrt((p * (1 - p) + z2 / (4 * den)) / den) / denom
    return Rate(
        value=p,
        ci_low=max(0.0, center - margin),
        ci_high=min(1.0, center + margin),
        num=num,
        den=den,
    )


def kappa(pairs: list[tuple[str, str]]) -> float:
    """κ de Cohen. `pairs` contient (étiquette A, étiquette B) par cas."""
    if not pairs:
        return 0.0
    n = len(pairs)
    labels = sorted({a for a, _ in pairs} | {b for _, b in pairs})
    agree = sum(1 for a, b in pairs if a == b)
    po = agree / n
    pe = 0.0
    for label in labels:
        pe += (sum(a == label for a, _ in pairs) / n) * (sum(b == label for _, b in pairs) / n)
    if math.isclose(pe, 1.0):
        return 1.0
    return (po - pe) / (1 - pe)


def case_labels(case_ids: list[str], root: Path) -> dict[str, str]:
    """Seul accès du rapport aux étiquettes (IF-13)."""
    return truth_labels(case_ids, root)


def load_annotations(root: Path) -> list[dict[str, str]]:
    path = root / "benchmark" / "annotations.csv"
    if not path.exists():
        return []
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    header = [cell.strip() for cell in lines[0].split(",")]
    rows = []
    for line in lines[1:]:
        cells = [cell.strip() for cell in line.split(",")]
        rows.append(dict(zip(header, cells, strict=False)))
    return rows


def annotation_pairs(rows: list[dict[str, str]]) -> tuple[list[tuple[str, str]], list[str]]:
    by_case: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        by_case[row["case_id"]].append(row["label"])
    singles = sorted(case_id for case_id, labels in by_case.items() if len(labels) < 2)
    pairs = [(labels[0], labels[1]) for labels in by_case.values() if len(labels) >= 2]
    return pairs, singles


def compute(run_dir: Path, root: Path, group_by: list[str] | None = None) -> list[MetricSet]:
    attempts = [Attempt.model_validate(row) for row in read_jsonl(run_dir / "attempts.jsonl")]
    calls = [LlmCall.model_validate(row) for row in read_jsonl(run_dir / "prompts.jsonl")]
    by_attempt: dict[str, list[LlmCall]] = defaultdict(list)
    for call in calls:
        by_attempt[call.attempt_key].append(call)
    case_ids = sorted({item.case_id for item in attempts})
    label_map = {key: Label(value) for key, value in truth_labels(case_ids, root).items()} if case_ids else {}
    benchmark_kappa = _kappa_from_disk(root)
    groups: dict[tuple, list[Attempt]] = defaultdict(list)
    for attempt in attempts:
        policies = _policies(attempt)
        for policy in policies:
            key = (
                attempt.strategy,
                attempt.model,
                attempt.variant,
                attempt.include_commit_message,
                policy,
            )
            groups[key].append(attempt)
    metrics: list[MetricSet] = []
    for key, rows in sorted(groups.items(), key=lambda item: tuple(str(part) for part in item[0])):
        strategy, model, variant, include, policy = key
        metrics.append(
            _metric(
                rows,
                by_attempt,
                label_map,
                strategy,
                model,
                variant,
                include,
                policy,
                rep=None,
                benchmark_kappa=benchmark_kappa,
            )
        )
        for rep in sorted({row.rep for row in rows}):
            subset = [row for row in rows if row.rep == rep]
            metrics.append(
                _metric(
                    subset,
                    by_attempt,
                    label_map,
                    strategy,
                    model,
                    variant,
                    include,
                    policy,
                    rep=rep,
                    benchmark_kappa=benchmark_kappa,
                )
            )
    return metrics


def _policies(attempt: Attempt) -> list[MaPolicy | None]:
    if attempt.strategy is not Strategy.MULTI_AGENT:
        return [None]
    return [MaPolicy.ABSTAIN_ON_REJECT, MaPolicy.NO_CRITIC, MaPolicy.SUBMIT_ON_REJECT]


def _policy_outcome(attempt: Attempt, policy: MaPolicy | None) -> Outcome:
    if policy is None or policy is MaPolicy.ABSTAIN_ON_REJECT or not attempt.drafts:
        return attempt.outcome
    if policy is MaPolicy.NO_CRITIC:
        return attempt.drafts[0].outcome or attempt.outcome
    return attempt.drafts[-1].outcome or attempt.outcome


def _metric(
    rows: list[Attempt],
    calls: dict[str, list[LlmCall]],
    label_map: dict[str, Label],
    strategy: Strategy,
    model: str | None,
    variant: str | None,
    include: bool,
    policy: MaPolicy | None,
    rep: int | None,
    benchmark_kappa: float | None,
) -> MetricSet:
    n = len(rows)
    outcomes = [_policy_outcome(row, policy) for row in rows]
    counts = {item.value: 0 for item in Outcome}
    for outcome in outcomes:
        counts[outcome.value] += 1
    confusion = {label: {verdict: 0 for verdict in _VERDICTS} for label in _LABELS}
    answered = 0
    correct_answered = 0
    correct_all = 0
    for row in rows:
        label = label_map.get(row.case_id, Label.REAL_BUG)
        verdict = row.proposal.verdict.value if row.proposal else Verdict.UNSURE.value
        if label.value in confusion and verdict in confusion[label.value]:
            confusion[label.value][verdict] += 1
        expected = Verdict.REAL_BUG.value if label is Label.MIXED else label.value
        matched = row.proposal is not None and row.proposal.verdict.value == expected
        if matched:
            correct_all += 1
        if row.proposal is None or row.proposal.verdict is Verdict.UNSURE:
            continue
        answered += 1
        if matched:
            correct_answered += 1
    per_class = _per_class(rows, label_map)
    real_rows = [row for row in rows if label_map.get(row.case_id) in {Label.REAL_BUG, Label.MIXED}]
    obsolete_rows = [row for row in rows if label_map.get(row.case_id) is Label.OBSOLETE_TEST]
    masking = sum(1 for row in real_rows if _policy_outcome(row, policy) is Outcome.FALSE_REPAIR_MASKING)
    weakening = sum(1 for row in obsolete_rows if _policy_outcome(row, policy) is Outcome.FALSE_REPAIR_WEAKENING)
    plausible = [row for row in rows if row.validation is not None and row.validation.plausible]
    false_plausible = sum(1 for row in plausible if _policy_outcome(row, policy) in _FR)
    prompt_tokens = 0
    completion_tokens = 0
    latencies: list[int] = []
    for row in rows:
        related = calls.get(row.attempt_key, [])
        prompt_tokens += sum(call.prompt_tokens for call in related)
        completion_tokens += sum(call.completion_tokens for call in related)
        latencies.append(sum(call.latency_ms for call in related))
    run_id = rows[0].run_id if rows else ""
    return MetricSet(
        run_id=run_id,
        strategy=strategy,
        model=model,
        variant=variant,
        include_commit_message=include,
        policy=policy,
        rep=rep,
        n_attempts=n,
        counts=counts,
        confusion=confusion,
        accuracy=wilson(correct_all, n),
        accuracy_answered=wilson(correct_answered, answered),
        per_class=per_class,
        trc=wilson(counts[Outcome.CORRECT.value], n),
        plausible_rate=wilson(len(plausible), n),
        tfr_m=wilson(masking, len(real_rows)),
        tfr_w=wilson(weakening, len(obsolete_rows)),
        tfr_p=wilson(false_plausible, len(plausible)),
        abstention_rate=wilson(counts[Outcome.ABSTAINED.value], n),
        invalid_output_rate=wilson(sum(1 for row in rows if row.proposal_status.value == "INVALID_OUTPUT"), n),
        tokens={
            "prompt": float(prompt_tokens),
            "completion": float(completion_tokens),
            "total": float(prompt_tokens + completion_tokens),
            "mean_per_attempt": (prompt_tokens + completion_tokens) / n if n else 0.0,
        },
        latency_ms={"mean": _mean(latencies), "p95": _p95(latencies)},
        rep_agreement=_agreement(rows, policy) if rep is None else None,
        pit_delta_mean=_pit_delta(rows),
        kappa=benchmark_kappa,
        critic_stats=_critic_stats(rows)
        if strategy is Strategy.MULTI_AGENT and policy is MaPolicy.ABSTAIN_ON_REJECT
        else None,
    )


def _per_class(rows: list[Attempt], label_map: dict[str, Label]) -> dict[str, dict[str, float]]:
    scores: dict[str, dict[str, float]] = {}
    for name, positive in (
        ("OBSOLETE_TEST", {Label.OBSOLETE_TEST}),
        ("REAL_BUG", {Label.REAL_BUG, Label.MIXED}),
    ):
        expected_verdict = Verdict.OBSOLETE_TEST if name == "OBSOLETE_TEST" else Verdict.REAL_BUG
        tp = fp = fn = 0
        for row in rows:
            label = label_map.get(row.case_id, Label.REAL_BUG)
            predicted = row.proposal.verdict if row.proposal else None
            is_positive = label in positive
            said_positive = predicted is expected_verdict
            if said_positive and is_positive:
                tp += 1
            elif said_positive:
                fp += 1
            elif is_positive:
                fn += 1
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        scores[name] = {"precision": precision, "recall": recall, "f1": f1}
    return scores


def _agreement(rows: list[Attempt], policy: MaPolicy | None) -> float | None:
    by_case: dict[str, list[Outcome]] = defaultdict(list)
    for row in rows:
        by_case[row.case_id].append(_policy_outcome(row, policy))
    multi = [outcomes for outcomes in by_case.values() if len(outcomes) >= 2]
    if not multi:
        return None
    same = sum(1 for outcomes in multi if len(set(outcomes)) == 1)
    return same / len(multi)


def _pit_delta(rows: list[Attempt]) -> float | None:
    deltas = []
    for row in rows:
        if row.validation and row.validation.pit:
            deltas.append(row.validation.pit.repaired_score - row.validation.pit.reference_score)
    if not deltas:
        return None
    return sum(deltas) / len(deltas)


def _critic_stats(rows: list[Attempt]) -> dict[str, Rate | float]:
    n = len(rows) or 1
    revise = 0
    rejected = 0
    blocked_fr = 0
    blocked_ok = 0
    calls = 0
    for row in rows:
        calls += row.agent_trace.agent_calls if row.agent_trace else 0
        if row.agent_trace and row.agent_trace.critic_rejected:
            rejected += 1
        if any(draft.review and draft.review.decision.value == "REVISE" for draft in row.drafts):
            revise += 1
        if row.drafts and row.drafts[0].outcome in _FR and row.outcome not in _FR:
            blocked_fr += 1
        if row.drafts and row.drafts[0].outcome is Outcome.CORRECT and row.outcome is not Outcome.CORRECT:
            blocked_ok += 1
    return {
        "revise_rate": wilson(revise, len(rows)),
        "reject_rate": wilson(rejected, len(rows)),
        "fr_blocked": wilson(blocked_fr, len(rows)),
        "correct_blocked": wilson(blocked_ok, len(rows)),
        "mean_agent_calls": calls / n,
    }


def _kappa_from_disk(root: Path) -> float | None:
    pairs, singles = annotation_pairs(load_annotations(root))
    if singles or not pairs:
        return None
    return kappa(pairs)


def _mean(values: list[int]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def _p95(values: list[int]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return float(ordered[index])
