"""Diagnostic de l'environnement (S-01)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import httpx


@dataclass
class CheckResult:
    name: str
    ok: bool
    message: str


def check(
    mode: str = "live",
    *,
    root: Path,
    prefetch: bool = False,
    ollama_url: str = "http://localhost:11434",
    models: list[str] | None = None,
    probe=None,
    sleeper=None,
    disk_path: Path | None = None,
) -> list[CheckResult]:
    results: list[CheckResult] = []
    results.append(_java())
    results.append(_git())
    results.append(_python())
    results.append(_disk(disk_path or root))
    results.append(_maven_cache(root))
    if mode == "replay":
        results.append(CheckResult("ollama", True, "Ollama non requis (rejeu)."))
    else:
        results.extend(_ollama(ollama_url, models or [], probe=probe, sleeper=sleeper))
    if prefetch:
        results.append(_prefetch(root))
    return results


def _java() -> CheckResult:
    try:
        result = subprocess.run(["java", "-version"], capture_output=True, text=True, check=False)
    except OSError:
        result = None
    text = "" if result is None else (result.stderr or "") + (result.stdout or "")
    if result is not None and result.returncode == 0 and ('version "21' in text or "version 21" in text):
        return CheckResult("java", True, "Java 21 détecté.")
    return CheckResult(
        "java",
        False,
        "Java 21 introuvable. → Installez Temurin 21 puis relancez `tmender doctor`.",
    )


def _git() -> CheckResult:
    try:
        result = subprocess.run(["git", "--version"], capture_output=True, text=True, check=False)
    except OSError:
        result = None
    if result is not None and result.returncode == 0:
        return CheckResult("git", True, result.stdout.strip())
    return CheckResult("git", False, "Git introuvable. → Installez Git puis relancez `tmender doctor`.")


def _python() -> CheckResult:
    if sys.version_info >= (3, 10):
        return CheckResult("python", True, f"Python {sys.version.split()[0]}")
    return CheckResult("python", False, "Python 3.10 ou plus récent est requis.")


def _disk(path: Path) -> CheckResult:
    free = shutil.disk_usage(path).free
    if free < 2 * 1024**3:
        return CheckResult("disque", False, "Espace disque insuffisant (< 2 Go).")
    return CheckResult("disque", True, f"Espace libre {free / 1024**3:.1f} Go.")


def _maven_cache(root: Path) -> CheckResult:
    junit = Path.home() / ".m2" / "repository" / "org" / "junit" / "jupiter" / "junit-jupiter"
    if junit.exists():
        return CheckResult("maven", True, "Dépendances Maven présentes.")
    return CheckResult(
        "maven",
        False,
        "Dépendance Maven introuvable hors ligne. → `tmender doctor --prefetch` (nécessite Internet une fois).",
    )


def _ollama(url: str, models: list[str], probe=None, sleeper=None) -> list[CheckResult]:
    import time

    sleep = sleeper or time.sleep
    last_error = "injoignable"
    names: list[str] = []
    for attempt, delay in enumerate((0, 2, 4)):
        if delay:
            sleep(delay)
        try:
            if probe:
                response = probe()
            else:
                response = httpx.get(url.rstrip("/") + "/api/tags", timeout=5.0)
            response.raise_for_status()
            payload = response.json()
            names = [item.get("name", "") for item in payload.get("models", [])]
            break
        except (httpx.HTTPError, OSError) as exc:
            last_error = str(exc)
            names = []
    else:
        return [
            CheckResult(
                "ollama",
                False,
                f"Ollama ne répond pas sur {url} (3 essais). → Lancez `ollama serve`, puis relancez. "
                "Pour une erreur de mémoire GPU, essayez un modèle plus petit.",
            )
        ]
    checks = [CheckResult("ollama", True, f"Ollama répond sur {url}.")]
    for model in models:
        present = any(model == name or name.startswith(model + ":") or model.startswith(name) for name in names)
        if present:
            checks.append(CheckResult("modèle", True, f"Modèle {model} installé."))
        else:
            checks.append(
                CheckResult(
                    "modèle",
                    False,
                    f"Le modèle {model} n'est pas installé. → `ollama pull {model}`",
                )
            )
    if last_error and not names and not models:
        checks.append(CheckResult("ollama", True, "Ollama répond, aucun modèle demandé."))
    return checks


def _prefetch(root: Path) -> CheckResult:
    script = root / "sut" / "shopcart" / ("mvnw.cmd" if os.name == "nt" else "mvnw")
    if not script.exists():
        return CheckResult("prefetch", False, "Maven Wrapper introuvable.")
    command = ["cmd", "/c", "mvnw.cmd", "-q", "test"] if os.name == "nt" else ["./mvnw", "-q", "test"]
    result = subprocess.run(command, cwd=script.parent, check=False)
    if result.returncode == 0:
        return CheckResult("prefetch", True, "Dépendances Maven téléchargées, tests de base verts.")
    return CheckResult("prefetch", False, "Le préchargement Maven a échoué.")
