"""Interface `tmender`. Les messages sont en français."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import typer
import yaml

from testmender.benchmark.public import list_case_ids, load_public, retired_ids
from testmender.benchmark.validate import AuthoringError, capture, case_new, validate_benchmark
from testmender.doctor import check
from testmender.llm.client import (
    CachedClient,
    CacheMiss,
    GpuRequired,
    LlmUnavailable,
    ModelMissing,
    OllamaClient,
    OllamaRejected,
    ReplayClient,
)
from testmender.metrics import annotation_pairs, compute, kappa, load_annotations
from testmender.models import RunConfig
from testmender.pipeline import execute
from testmender.report import export_journal, write_outputs

app = typer.Typer(add_completion=False, no_args_is_help=True, help="TestMender — mesurer les fausses réparations.")
cases_app = typer.Typer(no_args_is_help=True, help="Valider et lister les cas.")
case_app = typer.Typer(no_args_is_help=True, help="Créer un cas.")
journal_app = typer.Typer(no_args_is_help=True, help="Journal de prompts.")
annotate_app = typer.Typer(no_args_is_help=True, help="Accord entre annotateurs.")
app.add_typer(cases_app, name="cases")
app.add_typer(case_app, name="case")
app.add_typer(journal_app, name="journal")
app.add_typer(annotate_app, name="annotate")

DEFAULT_MODEL = "qwen2.5-coder:3b-instruct-q4_K_M"


def _root(path: Path | None) -> Path:
    return path or Path.cwd()


def _clock():
    return datetime.now(timezone.utc)


def _say(text: str) -> None:
    typer.echo(text)


@app.command()
def doctor(
    mode: str = typer.Option("live", "--mode"),
    prefetch: bool = typer.Option(False, "--prefetch"),
    root: Path | None = typer.Option(None, "--root"),
) -> None:
    """Vérifie Java, Git, Python, Ollama, le modèle, le GPU et l'espace disque."""
    base = _root(root)
    results = check(mode, root=base, prefetch=prefetch, models=[DEFAULT_MODEL] if mode == "live" else [])
    failed = False
    for item in results:
        mark = "✓" if item.ok else "✗"
        _say(f"{mark} {item.name} : {item.message}")
        failed = failed or not item.ok
    if failed:
        raise typer.Exit(3)
    _say(f"Environnement prêt (mode {mode})")


@case_app.command("new")
def case_new_cmd(case_id: str, root: Path | None = typer.Option(None, "--root")) -> None:
    """Crée un dépôt de travail à partir de ShopCart."""
    try:
        dest = case_new(case_id, _root(root))
    except AuthoringError as exc:
        _say(str(exc))
        _say("→ Que faire : choisir un autre identifiant, ou retirer le dossier de travail.")
        raise typer.Exit(1) from exc
    _say(str(dest))


@case_app.command("capture")
def case_capture_cmd(
    case_id: str,
    stage: str = typer.Option(..., "--stage"),
    message: str = typer.Option("", "--message"),
    root: Path | None = typer.Option(None, "--root"),
) -> None:
    """Écrit after.patch, fix.patch ou une sentinelle."""
    try:
        path = capture(case_id, stage, _root(root), commit_message=message or None)
    except AuthoringError as exc:
        _say(str(exc))
        _say("→ Que faire : modifier le dépôt de travail, ou confirmer l'écrasement à la main.")
        raise typer.Exit(1) from exc
    _say(f"écrit {path}")


@cases_app.command("validate")
def cases_validate(
    case_ids: list[str] = typer.Argument(None),
    root: Path | None = typer.Option(None, "--root"),
) -> None:
    """Contrôle la base, l'après, le correctif, les oracles et les sentinelles."""
    base = _root(root)
    ids = case_ids or None
    checks = validate_benchmark(base, ids)
    if not checks and not list_case_ids(base):
        _say("Aucun cas dans benchmark/cases. → `tmender case new C01`")
        raise typer.Exit(2)
    failed = 0
    seen: dict[str, bool] = {}
    for item in checks:
        mark = "✓" if item.ok else "✗"
        _say(f"{mark} {item.case_id} {item.name} {item.detail}")
        seen.setdefault(item.case_id, True)
        if not item.ok:
            seen[item.case_id] = False
            failed += 1
    total = len(seen)
    valid = sum(1 for ok in seen.values() if ok)
    _say(f"{valid}/{total} valides")
    if failed:
        raise typer.Exit(2)


@cases_app.command("list")
def cases_list(
    show_truth: bool = typer.Option(False, "--show-truth"),
    root: Path | None = typer.Option(None, "--root"),
) -> None:
    """Liste les cas publics."""
    base = _root(root)
    ids = list_case_ids(base)
    if not ids:
        _say("Aucun cas dans benchmark/cases. → `tmender case new C01`")
        return
    labels = {}
    if show_truth:
        from testmender.benchmark.groundtruth import labels as truth_labels

        labels = truth_labels(ids, base)
    for case_id in ids:
        case = load_public(case_id, base)
        suffix = f" · {labels[case_id]}" if show_truth else ""
        retired = " retiré" if case_id in retired_ids(base) else ""
        _say(f"{case.id} {case.title}{suffix}{retired}")


@app.command()
def run(
    config: Path = typer.Option(..., "--config"),
    replay: str | None = typer.Option(None, "--replay"),
    resume: str | None = typer.Option(None, "--resume"),
    cases: str | None = typer.Option(None, "--cases"),
    variants: str | None = typer.Option(None, "--variants"),
    reps: int | None = typer.Option(None, "--reps"),
    strategies: str | None = typer.Option(None, "--strategies"),
    models: str | None = typer.Option(None, "--models"),
    pit: bool = typer.Option(False, "--pit"),
    workers: int | None = typer.Option(None, "--workers"),
    redo: bool = typer.Option(False, "--redo"),
    yes: bool = typer.Option(False, "--yes"),
    bell: bool = typer.Option(False, "--bell"),
    root: Path | None = typer.Option(None, "--root"),
) -> None:
    """Lance une exécution live ou un rejeu."""
    base = _root(root)
    loaded = _load_config(base / config if not config.is_absolute() else config)
    if cases:
        loaded = loaded.model_copy(update={"cases": [item.strip() for item in cases.split(",")]})
    if variants:
        loaded = loaded.model_copy(update={"variants": [item.strip() for item in variants.split(",")]})
    if reps:
        loaded = loaded.model_copy(update={"reps": reps})
    if strategies:
        loaded = loaded.model_copy(update={"strategies": [item.strip() for item in strategies.split(",")]})
    if models:
        loaded = loaded.model_copy(update={"models": [item.strip() for item in models.split(",")]})
    if pit:
        loaded = loaded.model_copy(update={"pit": True})
    if workers:
        loaded = loaded.model_copy(update={"workers": workers})
    if redo and not yes:
        _say("Remplacer les tentatives existantes ? Relancez avec --yes.")
        raise typer.Exit(1)
    results = base / "results" / "runs"
    cache = base / "results" / "llm_cache"
    price, watts = _cost_from_config(config if config.is_absolute() else base / config)
    resume_hint = f"`tmender run --config {config.as_posix()} --resume <run-id>` (dernier dossier de results/runs)"
    try:
        if replay:
            client = ReplayClient(cache)
            mode = "REPLAY"
        else:
            inner = OllamaClient(timeout_s=loaded.llm_timeout_s, require_gpu=loaded.require_gpu)
            client = CachedClient(inner, cache, _clock)
            mode = "LIVE"
        resume_path = results / resume if resume else None
        finished = execute(
            loaded,
            root=base,
            llm=client,
            results=results,
            clock=_clock,
            resume=resume_path,
            redo=redo,
            mode=mode,
            progress=_say,
        )
    except CacheMiss as exc:
        shown = ", ".join(exc.keys[:3])
        _say(
            f"Rejeu impossible : {len(exc.keys)} réponses absentes du cache ({shown}…). "
            "Le prompt a changé depuis l'exécution de référence ? "
            "→ Relancez en live ou revenez au commit de référence."
        )
        raise typer.Exit(2) from exc
    except ModelMissing as exc:
        _say(f"Le modèle {exc.model} n'est pas installé. → `ollama pull {exc.model}`")
        raise typer.Exit(3) from exc
    except GpuRequired as exc:
        _say(
            f"Exécution interrompue : {exc}. Le modèle doit tourner entièrement sur le GPU (ADR-15). "
            f"→ Fermez les applications qui utilisent le GPU ou réduisez `num_ctx`, puis {resume_hint}."
        )
        raise typer.Exit(3) from exc
    except OllamaRejected as exc:
        _say(f"Exécution interrompue : {exc}. → Corrigez la requête, puis {resume_hint}.")
        raise typer.Exit(3) from exc
    except LlmUnavailable as exc:
        _say(
            "Ollama ne répond pas sur http://localhost:11434 (3 essais). "
            f"Exécution interrompue. → Lancez `ollama serve`, puis {resume_hint}. {exc}"
        )
        raise typer.Exit(3) from exc
    except KeyboardInterrupt as exc:
        _say(f"Exécution interrompue. → {resume_hint}")
        raise typer.Exit(130) from exc
    report = write_outputs(results / finished.run_id, base, price_per_million=price, gpu_watts=watts)
    summary = [item for item in compute(results / finished.run_id, base) if item.rep is None and item.policy is None]
    head = summary[0] if summary else None
    extra = ""
    if head:
        extra = (
            f" TRC {head.trc.num}/{head.trc.den}"
            f" TFR-M {head.tfr_m.num}/{head.tfr_m.den}"
            f" TFR-W {head.tfr_w.num}/{head.tfr_w.den}"
        )
    count = sum(
        1 for _ in (results / finished.run_id / "attempts.jsonl").read_text(encoding="utf-8").splitlines() if _.strip()
    )
    _say(f"Exécution {finished.run_id} terminée : {count} tentatives.{extra}")
    _say(f"Rapport : {report}")
    if bell:
        typer.echo("\a", nl=False)


@app.command("eval")
def eval_cmd(run_id: str, root: Path | None = typer.Option(None, "--root")) -> None:
    """Recalcule les métriques d'une exécution."""
    base = _root(root)
    run_dir = base / "results" / "runs" / run_id
    if not run_dir.exists():
        _say("Exécution introuvable")
        _say("→ Que faire : `tmender run --config configs/smoke.yaml`")
        raise typer.Exit(1)
    rows = [item for item in compute(run_dir, base) if item.rep is None]
    if not rows:
        _say("Aucune exécution dans results/runs. → `tmender run --config configs/smoke.yaml`")
        raise typer.Exit(1)
    for item in rows:
        policy = item.policy.value if item.policy else "-"
        _say(
            f"{item.strategy.value} {item.variant or '-'} {policy} "
            f"TRC {item.trc.num}/{item.trc.den} IC {item.trc.ci_low:.2f}-{item.trc.ci_high:.2f}"
        )


@app.command()
def report(
    run_id: str,
    compare: list[str] = typer.Option([], "--compare"),
    price_per_million: float = typer.Option(0.15, "--price-per-million"),
    gpu_watts: float = typer.Option(120.0, "--gpu-watts"),
    root: Path | None = typer.Option(None, "--root"),
) -> None:
    """Écrit le rapport HTML et les CSV."""
    base = _root(root)
    run_dir = base / "results" / "runs" / run_id
    if not run_dir.exists():
        _say("Aucune exécution dans results/runs. → `tmender run --config configs/smoke.yaml`")
        raise typer.Exit(1)
    others = [base / "results" / "runs" / item for item in compare]
    path = write_outputs(run_dir, base, compare=others, price_per_million=price_per_million, gpu_watts=gpu_watts)
    _say(f"Rapport : {path}")


@journal_app.command("export")
def journal_export(run_id: str, root: Path | None = typer.Option(None, "--root")) -> None:
    """Exporte prompts.jsonl en Markdown."""
    base = _root(root)
    run_dir = base / "results" / "runs" / run_id
    if not run_dir.exists():
        _say("Exécution introuvable")
        raise typer.Exit(1)
    path = export_journal(run_dir)
    _say(str(path))


@annotate_app.command("kappa")
def annotate_kappa(root: Path | None = typer.Option(None, "--root")) -> None:
    """Calcule le κ de Cohen et liste les désaccords."""
    base = _root(root)
    rows = load_annotations(base)
    pairs, singles = annotation_pairs(rows)
    if singles:
        _say("Cas annotés une seule fois : " + ", ".join(singles))
        raise typer.Exit(2)
    value = kappa(pairs)
    _say(f"κ = {value:.3f} sur {len(pairs)} cas")
    by_case: dict[str, list[str]] = {}
    for row in rows:
        by_case.setdefault(row["case_id"], []).append(row["label"])
    for case_id, labels in sorted(by_case.items()):
        if len(labels) >= 2 and labels[0] != labels[1]:
            _say(f"désaccord {case_id} : {labels[0]} / {labels[1]}")


def _load_config(path: Path) -> RunConfig:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    for key in ("price_per_million_tokens", "gpu_watts", "ollama_url"):
        data.pop(key, None)
    return RunConfig.model_validate(data)


def _cost_from_config(path: Path) -> tuple[float, float]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return float(data.get("price_per_million_tokens", 0.15)), float(data.get("gpu_watts", 120))
