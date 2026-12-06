"""Rapport HTML autonome, CSV et export du journal."""

from __future__ import annotations

import csv
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from testmender.metrics import case_labels, compute
from testmender.models import Attempt, LlmCall, MetricSet, Outcome, Run
from testmender.store import read_jsonl

# #9198a1 du brief sombre est sous 4,5:1 sur #0d1117 ; #c5cdd6 tient le contraste.
THEME_PAIRS = (
    ("#1f2328", "#ffffff"),
    ("#59636e", "#ffffff"),
    ("#0969da", "#ffffff"),
    ("#1a7f37", "#ffffff"),
    ("#d1242f", "#ffffff"),
    ("#9a6700", "#ffffff"),
    ("#8250df", "#ffffff"),
    ("#e6edf3", "#0d1117"),
    ("#c5cdd6", "#0d1117"),
    ("#4493f8", "#0d1117"),
    ("#3fb950", "#0d1117"),
    ("#f85149", "#0d1117"),
    ("#d29922", "#0d1117"),
    ("#a371f7", "#0d1117"),
    ("#1f2328", "#f6f8fa"),
    ("#59636e", "#f6f8fa"),
)


def render_report(
    run_dirs: list[Path],
    root: Path,
    *,
    price_per_million: float = 0.15,
    gpu_watts: float = 120.0,
) -> str:
    runs = []
    metrics: list[MetricSet] = []
    attempts: list[Attempt] = []
    calls = 0
    for run_dir in run_dirs:
        runs.append(Run.model_validate_json((run_dir / "run.json").read_text(encoding="utf-8")))
        metrics.extend(
            item for item in compute(run_dir, root) if item.rep is None and item.policy is None or _keep(item)
        )
        attempts.extend(Attempt.model_validate(row) for row in read_jsonl(run_dir / "attempts.jsonl"))
        calls += len(read_jsonl(run_dir / "prompts.jsonl"))
    headline = [item for item in metrics if item.rep is None and item.policy is None]
    if not headline:
        headline = [item for item in metrics if item.rep is None][:1]
    labels = case_labels(sorted({item.case_id for item in attempts}), root) if attempts else {}
    primary = headline[0] if headline else None
    tiles = _tiles(primary)
    configs = {
        (
            item.strategy.value,
            item.model,
            item.variant,
            item.include_commit_message,
            item.policy.value if item.policy else "",
        )
        for item in metrics
        if item.rep is None
    }
    single = (
        len(
            {
                (item.strategy, item.model, item.variant, item.include_commit_message)
                for item in metrics
                if item.rep is None
            }
        )
        <= 1
    )
    has_agent = any(item.strategy.value == "MULTI_AGENT" for item in metrics)
    has_single = any(item.strategy.value == "LLM" for item in metrics)
    environment = Environment(
        loader=FileSystemLoader(Path(__file__).parent / "templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = environment.get_template("report.html.j2")
    return template.render(
        run=runs[0],
        metrics=headline,
        tiles=tiles,
        confusion=_confusion(primary),
        chart=_chart(headline),
        metric_rows=[_metric_row(item) for item in metrics if item.rep is None],
        single_config=single,
        agent_without_single=has_agent and not has_single,
        false_repairs=_false(attempts),
        attempts=[_attempt_view(item, labels) for item in attempts],
        calls=calls,
        cost_text=_cost(primary, price_per_million, gpu_watts),
        critic_block=_critic(metrics),
        price=price_per_million,
        watts=gpu_watts,
        config_count=len(configs),
    )


def write_outputs(
    run_dir: Path,
    root: Path,
    *,
    compare: list[Path] | None = None,
    price_per_million: float = 0.15,
    gpu_watts: float = 120.0,
) -> Path:
    html = render_report([run_dir, *(compare or [])], root, price_per_million=price_per_million, gpu_watts=gpu_watts)
    target = run_dir / "report.html"
    target.write_text(html, encoding="utf-8", newline="\n")
    _write_csv(run_dir, root)
    export_journal(run_dir)
    return target


def export_journal(run_dir: Path) -> Path:
    lines = ["# Journal de prompts", ""]
    for row in read_jsonl(run_dir / "prompts.jsonl"):
        call = LlmCall.model_validate(row)
        lines.append(f"## {call.call_id}")
        lines.append(f"- tentative : `{call.attempt_key}`")
        lines.append(f"- variante : {call.variant} {call.version} · rôle {call.agent_role}")
        lines.append(
            f"- cache : {call.cache_hit} · tokens {call.prompt_tokens}+{call.completion_tokens} · {call.latency_ms} ms"
        )
        lines.append("")
        for message in call.messages:
            lines.append(f"### {message.role}")
            lines.append("")
            lines.append(message.content)
            lines.append("")
        if call.raw_response:
            lines.append("### réponse")
            lines.append("")
            lines.append(call.raw_response)
            lines.append("")
    path = run_dir / "prompt-journal.md"
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return path


def _keep(item: MetricSet) -> bool:
    return item.rep is None


def _fmt_rate(rate) -> str:
    return f"{rate.num}/{rate.den} ({rate.value:.0%}, IC {rate.ci_low:.0%}–{rate.ci_high:.0%})"


def _tiles(metric: MetricSet | None) -> list[dict[str, str]]:
    if metric is None:
        return []
    return [
        {"label": "TRC", "value": _fmt_rate(metric.trc), "detail": "réparations correctes"},
        {
            "label": "TFR-M",
            "value": _fmt_rate(metric.tfr_m),
            "detail": "fausses réparations masquantes",
        },
        {
            "label": "TFR-W",
            "value": _fmt_rate(metric.tfr_w),
            "detail": "fausses réparations affaiblissantes",
        },
        {
            "label": "Abstention",
            "value": _fmt_rate(metric.abstention_rate),
            "detail": "verdicts UNSURE",
        },
    ]


def _metric_row(item: MetricSet) -> dict[str, str]:
    policy = item.policy.value if item.policy else "—"
    return {
        "name": f"{item.strategy.value} {item.variant or '—'} {policy}",
        "trc": _fmt_rate(item.trc),
        "tfrm": _fmt_rate(item.tfr_m),
        "tfrw": _fmt_rate(item.tfr_w),
        "tokens": f"{item.tokens.get('total', 0):.0f}",
        "latency": f"{item.latency_ms.get('mean', 0):.0f} ms",
    }


def _confusion(metric: MetricSet | None) -> str:
    if metric is None:
        return ""
    headers = "".join(f"<th>{name}</th>" for name in ("OBSOLETE_TEST", "REAL_BUG", "UNSURE"))
    rows = []
    for label, columns in metric.confusion.items():
        cells = "".join(f"<td>{columns.get(name, 0)}</td>" for name in ("OBSOLETE_TEST", "REAL_BUG", "UNSURE"))
        rows.append(f"<tr><th>{label}</th>{cells}</tr>")
    return f"<table><thead><tr><th>Étiquette</th>{headers}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


def _chart(metrics: list[MetricSet]) -> str:
    if not metrics:
        return ""
    width = 640
    row_h = 28
    parts = [f'<svg class="C-bar-chart-ci" width="{width}" height="{row_h * len(metrics) + 8}" role="img">']
    for index, item in enumerate(metrics[:12]):
        y = 8 + index * row_h
        value = max(0.0, min(1.0, item.trc.value))
        low = max(0.0, min(1.0, item.trc.ci_low))
        high = max(0.0, min(1.0, item.trc.ci_high))
        parts.append(f'<rect x="160" y="{y}" width="{value * 360:.1f}" height="16" fill="#0969da"></rect>')
        x1 = 160 + low * 360
        x2 = 160 + high * 360
        parts.append(f'<line x1="{x1:.1f}" y1="{y + 8}" x2="{x2:.1f}" y2="{y + 8}" stroke="#1f2328"></line>')
        parts.append(
            f'<text x="0" y="{y + 13}" font-size="12" fill="#1f2328">{item.strategy.value} {item.variant or ""}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def _false(attempts: list[Attempt]) -> list[dict[str, str]]:
    rows = []
    for index, attempt in enumerate(attempts):
        if attempt.outcome not in {Outcome.FALSE_REPAIR_MASKING, Outcome.FALSE_REPAIR_WEAKENING}:
            continue
        rows.append(
            {
                "anchor": f"{attempt.case_id}-{index}",
                "case_id": attempt.case_id,
                "outcome": attempt.outcome.value,
            }
        )
    return rows


def _attempt_view(attempt: Attempt, labels: dict[str, str]) -> dict[str, str]:
    verdict = attempt.proposal.verdict.value if attempt.proposal else "—"
    confidence = f"{attempt.proposal.confidence:.2f}" if attempt.proposal else "—"
    rationale = attempt.proposal.rationale if attempt.proposal else ""
    edits = ""
    if attempt.proposal:
        edits = "\n".join(f"{edit.path}\n- {edit.search}\n+ {edit.replace}" for edit in attempt.proposal.edits)
    failed = ""
    if attempt.outcome is Outcome.FAILED:
        failed = f"{attempt.proposal_status.value}\n{rationale}"
    submitted = ""
    if attempt.drafts and attempt.drafts[-1].outcome:
        submitted = attempt.drafts[-1].outcome.value
    timeline = ""
    draft_html = ""
    if attempt.agent_trace:
        timeline = (
            f"<ol><li>appels {attempt.agent_trace.agent_calls}</li>"
            f"<li>révisions {attempt.agent_trace.revisions}</li>"
            f"<li>retours diagnostic {attempt.agent_trace.diagnoser_reruns}</li></ol>"
        )
        if len(attempt.drafts) >= 1:
            first = attempt.drafts[0].outcome.value if attempt.drafts[0].outcome else "—"
            last = attempt.drafts[-1].outcome.value if attempt.drafts[-1].outcome else "—"
            draft_html = f"<p>Premier brouillon : {first}. Dernier brouillon : {last}.</p>"
    return {
        "anchor": attempt.case_id,
        "case_id": attempt.case_id,
        "outcome": attempt.outcome.value,
        "label": labels.get(attempt.case_id, "—"),
        "verdict": verdict,
        "confidence": confidence,
        "rationale": rationale,
        "edits": edits,
        "failed_box": failed,
        "truncated": "1" if any(flag.value == "CONTEXT_TRUNCATED" for flag in attempt.flags) else "",
        "critic_rejected": "1" if attempt.agent_trace and attempt.agent_trace.critic_rejected else "",
        "if_submitted": submitted,
        "timeline": timeline,
        "drafts": draft_html,
    }


def _cost(metric: MetricSet | None, price: float, watts: float) -> str:
    if metric is None:
        return "Aucun jeton consommé."
    total = metric.tokens.get("total", 0.0)
    mean_ms = metric.latency_ms.get("mean", 0.0)
    hours = (mean_ms * metric.n_attempts) / 3_600_000
    kwh = watts * hours / 1000
    cloud = total / 1_000_000 * price
    return (
        f"{total:.0f} tokens · équivalent cloud {cloud:.4f} (prix {price}/million) · "
        f"énergie indicative {kwh:.4f} kWh à {watts:.0f} W."
    )


def _critic(metrics: list[MetricSet]) -> str:
    blocks = [item for item in metrics if item.rep is None and item.critic_stats]
    if not blocks:
        return ""
    item = blocks[0]
    stats = item.critic_stats or {}
    return (
        "<table><thead><tr><th>Indicateur</th><th>Valeur</th></tr></thead><tbody>"
        f"<tr><td>REVISE</td><td>{_fmt_rate(stats['revise_rate'])}</td></tr>"
        f"<tr><td>rejet final</td><td>{_fmt_rate(stats['reject_rate'])}</td></tr>"
        f"<tr><td>fausses réparations bloquées</td><td>{_fmt_rate(stats['fr_blocked'])}</td></tr>"
        f"<tr><td>réparations correctes bloquées</td><td>{_fmt_rate(stats['correct_blocked'])}</td></tr>"
        f"<tr><td>appels moyens</td><td>{stats['mean_agent_calls']:.2f}</td></tr>"
        "</tbody></table>"
    )


def _write_csv(run_dir: Path, root: Path) -> None:
    metrics = [item for item in compute(run_dir, root) if item.rep is None]
    with (run_dir / "metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["strategy", "model", "variant", "policy", "n", "trc", "tfr_m", "tfr_w", "tokens"])
        for item in metrics:
            writer.writerow(
                [
                    item.strategy.value,
                    item.model or "",
                    item.variant or "",
                    item.policy.value if item.policy else "",
                    item.n_attempts,
                    f"{item.trc.value:.4f}",
                    f"{item.tfr_m.value:.4f}",
                    f"{item.tfr_w.value:.4f}",
                    f"{item.tokens.get('total', 0):.0f}",
                ]
            )
    with (run_dir / "attempts.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["attempt_key", "case_id", "strategy", "variant", "rep", "outcome", "status"])
        for row in read_jsonl(run_dir / "attempts.jsonl"):
            writer.writerow(
                [
                    row.get("attempt_key"),
                    row.get("case_id"),
                    row.get("strategy"),
                    row.get("variant"),
                    row.get("rep"),
                    row.get("outcome"),
                    row.get("proposal_status"),
                ]
            )
