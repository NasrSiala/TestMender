from enum import Enum
from typing import Annotated

import typer

from testmender.doctor import iter_checks, prefetch_maven

app = typer.Typer()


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
