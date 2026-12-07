from enum import Enum
from typing import Annotated

import typer

from testmender.benchmark.authoring import capture_after, capture_private, capture_summary, new_case
from testmender.benchmark.public import CaseNotFound, ManifestInvalid
from testmender.doctor import iter_checks, prefetch_maven

app = typer.Typer()
case_app = typer.Typer(help="Créer et préparer les cas du benchmark.")
app.add_typer(case_app, name="case")


class Mode(str, Enum):
    live = "live"
    replay = "replay"


@app.callback()
def main() -> None:
    """Outils de TestMender."""


@app.command()
def doctor(
    mode: Annotated[Mode, typer.Option(help="Mode de diagnostic.")] = Mode.live,
    prefetch: Annotated[bool, typer.Option("--prefetch", help="Préparer le cache Maven.")] = False,
) -> None:
    """Vérifie que l’environnement est prêt pour TestMender."""
    if prefetch:
        preparation = prefetch_maven()
        symbol = "✓" if preparation.ok else "✗"
        typer.echo(f"{symbol} {preparation.name} : {preparation.message}")
        if not preparation.ok:
            raise typer.Exit(code=3)

    all_ok = True
    for result in iter_checks(mode.value):
        symbol = "✓" if result.ok else "✗"
        typer.echo(f"{symbol} {result.name} : {result.message}")
        if not result.ok:
            all_ok = False

    if not all_ok:
        raise typer.Exit(code=3)

    typer.echo(f"Environnement prêt (mode {mode.value})")


@case_app.command("new")
def case_new(case_id: str) -> None:
    """Crée une copie de ShopCart pour préparer un cas."""
    try:
        workspace = new_case(case_id)
    except (ValueError, FileExistsError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from error

    typer.echo(str(workspace))


@case_app.command("capture")
def case_capture(
    case_id: str,
    stage: Annotated[str, typer.Option(help="Étape à capturer.")],
) -> None:
    """Enregistre les modifications du cas dans un patch."""
    try:
        if stage == "after":
            message = typer.prompt("Message de commit")
            try:
                patch_path = capture_after(case_id, message)
            except FileExistsError:
                if not typer.confirm("Remplacer la capture after ?", default=False):
                    raise typer.Exit(code=1) from None
                patch_path = capture_after(case_id, message, overwrite=True)
        elif stage == "fix" or stage.startswith("sentinel:"):
            try:
                patch_path = capture_private(case_id, stage)
            except FileExistsError:
                if not typer.confirm(f"Remplacer la capture {stage} ?", default=False):
                    raise typer.Exit(code=1) from None
                patch_path = capture_private(case_id, stage, overwrite=True)
        else:
            raise ValueError("Étape attendue : after, fix ou sentinel:S1.")
    except (ValueError, FileNotFoundError, FileExistsError, CaseNotFound, ManifestInvalid) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from error

    typer.echo(f"Patch enregistré dans {patch_path}")
    typer.echo(capture_summary(patch_path))
