"""Diagnostic de l'environnement (S-01)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import httpx

from testmender.llm.client import GPU_ALL_LAYERS, gpu_share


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
    require_gpu: bool = True,
    gpu_probe=None,
    loader=None,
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
        ollama = _ollama(ollama_url, models or [], probe=probe, sleeper=sleeper)
        results.extend(ollama)
        if require_gpu:
            results.append(_gpu(gpu_probe))
            model_checks = [item for item in ollama if item.name == "modèle"]
            installed = [model for model, item in zip(models or [], model_checks) if item.ok]
            if results[-1].ok:
                results.extend(_offload(ollama_url, model, loader) for model in installed)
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


def _gpu(probe=None) -> CheckResult:
    """GPU NVIDIA présent (ADR-15) : nom et mémoire via `nvidia-smi`."""
    command = ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"]
    try:
        result = probe() if probe else subprocess.run(command, capture_output=True, text=True, check=False)
    except OSError:
        result = None
    lines = [] if result is None or result.returncode != 0 else (result.stdout or "").strip().splitlines()
    if not lines:
        return CheckResult(
            "gpu",
            False,
            "Aucun GPU NVIDIA détecté. → Installez le pilote NVIDIA ; TestMender refuse d'exécuter le modèle sur CPU.",
        )
    name, _, memory = lines[0].rpartition(",")
    return CheckResult("gpu", True, f"{name.strip()} ({memory.strip()} Mio).")


def _offload(url: str, model: str, loader=None) -> CheckResult:
    """Charge le modèle avec toutes ses couches sur le GPU, puis lit `/api/ps`."""
    base = url.rstrip("/")
    try:
        if loader:
            loaded = loader(model)
        else:
            httpx.post(
                base + "/api/generate",
                json={"model": model, "prompt": "", "keep_alive": "5m", "options": {"num_gpu": GPU_ALL_LAYERS}},
                timeout=300.0,
            ).raise_for_status()
            response = httpx.get(base + "/api/ps", timeout=5.0)
            response.raise_for_status()
            loaded = response.json().get("models", [])
    except (httpx.HTTPError, OSError, ValueError) as exc:
        return CheckResult("gpu-modèle", False, f"Chargement de {model} impossible : {exc}")
    size, size_vram = gpu_share(loaded, model)
    if size > 0 and size_vram >= size:
        return CheckResult("gpu-modèle", True, f"{model} entièrement sur le GPU ({size_vram / 1024**3:.1f} Go).")
    share = 0 if size <= 0 else round(100 * size_vram / size)
    return CheckResult(
        "gpu-modèle",
        False,
        f"{model} n'est qu'à {share} % sur le GPU. → Fermez les applications qui utilisent le GPU, "
        "réduisez `num_ctx` ou choisissez un modèle plus petit.",
    )


def _prefetch(root: Path) -> CheckResult:
    script = root / "sut" / "shopcart" / ("mvnw.cmd" if os.name == "nt" else "mvnw")
    if not script.exists():
        return CheckResult("prefetch", False, "Maven Wrapper introuvable.")
    command = ["cmd", "/c", "mvnw.cmd", "-q", "test"] if os.name == "nt" else ["./mvnw", "-q", "test"]
    result = subprocess.run(command, cwd=script.parent, check=False)
    if result.returncode == 0:
        return CheckResult("prefetch", True, "Dépendances Maven téléchargées, tests de base verts.")
    return CheckResult("prefetch", False, "Le préchargement Maven a échoué.")
