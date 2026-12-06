import os
import re
import shutil
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import httpx


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    message: str


def check_jdk() -> CheckResult:
    try:
        result = subprocess.run(
            ["javac", "-version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return CheckResult(
            "JDK",
            False,
            "Java 21 introuvable. → Installez Temurin 21 puis relancez `tmender doctor`.",
        )

    version = (result.stdout or result.stderr).strip()
    if result.returncode == 0 and (version == "javac 21" or version.startswith("javac 21.")):
        return CheckResult("JDK", True, version)

    return CheckResult("JDK", False, f"Version détectée : {version}. → Installez Temurin 21.")


def check_git() -> CheckResult:
    conseil = "Installez Git 2.40 ou plus récent, puis relancez `tmender doctor`."
    try:
        result = subprocess.run(
            ["git", "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return CheckResult("Git", False, f"Git indisponible. → {conseil}")

    version = result.stdout.strip()
    match = re.match(r"git version (\d+)\.(\d+)\b", version)
    if result.returncode == 0 and match:
        major, minor = map(int, match.groups())
        if (major, minor) >= (2, 40):
            return CheckResult("Git", True, version)
        return CheckResult("Git", False, f"{version} est trop ancien. → {conseil}")

    return CheckResult("Git", False, f"Version de Git illisible. → {conseil}")


def check_python() -> CheckResult:
    version = sys.version_info
    message = f"Python {version.major}.{version.minor}.{version.micro}"

    if (version.major, version.minor) >= (3, 10):
        return CheckResult("Python", True, message)

    return CheckResult(
        "Python",
        False,
        f"{message} est trop ancien. → Utilisez Python 3.10 ou plus récent.",
    )


def check_disk() -> CheckResult:
    try:
        free_bytes = shutil.disk_usage(".").free
    except OSError:
        return CheckResult(
            "Disque", False, "Espace libre illisible. → Vérifiez l’accès au dossier du projet."
        )

    message = f"{free_bytes / 1_000_000_000:.2f} Go libres"
    if free_bytes >= 2_000_000_000:
        return CheckResult("Disque", True, message)

    return CheckResult("Disque", False, f"{message}. → Libérez de l’espace pour atteindre 2 Go.")


def find_cached_maven() -> Path | None:
    maven_home = Path(os.environ.get("MAVEN_USER_HOME") or Path.home() / ".m2")
    distribution = maven_home / "wrapper" / "dists" / "apache-maven-3.9.9"
    executable = "mvn.cmd" if os.name == "nt" else "mvn"

    for candidate in distribution.glob(f"*/bin/{executable}"):
        if candidate.is_file():
            return candidate

    return None


def check_maven() -> CheckResult:
    maven = find_cached_maven()
    if maven is None:
        return CheckResult(
            "Maven", False, "Maven absent du cache. → Lancez `tmender doctor --prefetch`."
        )

    pom = Path("sut/shopcart/pom.xml")
    if not pom.is_file():
        return CheckResult(
            "Maven", False, "ShopCart introuvable. → Lancez doctor depuis la racine du projet."
        )

    try:
        result = subprocess.run(
            [str(maven), "-o", "-f", str(pom), "-DskipTests", "test"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=10,
        )
    except subprocess.TimeoutExpired:
        return CheckResult("Maven", False, "Le contrôle Maven a dépassé 10 secondes.")
    except OSError as error:
        return CheckResult("Maven", False, f"Impossible de lancer Maven : {error}")

    if result.returncode == 0:
        return CheckResult("Maven", True, "Vérification hors ligne de ShopCart réussie.")

    output = result.stdout + "\n" + result.stderr
    if "offline mode" in output.lower():
        return CheckResult(
            "Maven", False, "Dépendance Maven introuvable hors ligne. → `tmender doctor --prefetch`"
        )

    detail = next(
        (line for line in output.splitlines() if line.startswith("[ERROR]")),
        f"Maven a renvoyé le code {result.returncode}.",
    )
    return CheckResult("Maven", False, detail)


def check_ollama_model() -> CheckResult:
    expected = "qwen2.5-coder:7b-instruct-q4_K_M"
    try:
        with httpx.Client(timeout=10, trust_env=False) as client:
            response = client.get("http://localhost:11434/api/tags")
            response.raise_for_status()
    except httpx.RequestError:
        return CheckResult(
            "Ollama",
            False,
            "Ollama injoignable. → Vérifiez que le serveur écoute sur le port 11434.",
        )
    except httpx.HTTPStatusError as error:
        return CheckResult("Ollama", False, f"Ollama a répondu HTTP {error.response.status_code}.")

    try:
        models = response.json()["models"]
        names = [model["name"] for model in models]
    except (ValueError, KeyError, TypeError):
        return CheckResult("Ollama", False, "La liste des modèles reçue est illisible.")

    if expected in names:
        return CheckResult("Modèle Ollama", True, f"{expected} est installé.")

    return CheckResult(
        "Modèle Ollama", False, f"Le modèle {expected} est absent. → ollama pull {expected}"
    )


def iter_checks(mode: str) -> Iterator[CheckResult]:
    if mode not in ("live", "replay"):
        raise ValueError("Le mode doit être 'live' ou 'replay'.")

    yield check_jdk()
    yield check_git()
    yield check_python()
    yield check_disk()
    yield check_maven()

    if mode == "live":
        server = check_ollama_version()
        yield server
        if server.ok:
            yield check_ollama_model()


def check(mode: str) -> list[CheckResult]:
    return list(iter_checks(mode))


def prefetch_maven() -> CheckResult:
    shopcart = Path("sut/shopcart").resolve()
    wrapper = shopcart / ("mvnw.cmd" if os.name == "nt" else "mvnw")

    if not wrapper.is_file():
        return CheckResult(
            "Maven", False, "Wrapper introuvable. → Lancez doctor depuis la racine du projet."
        )

    try:
        result = subprocess.run([str(wrapper), "-B", "test"], cwd=shopcart, timeout=300)
    except subprocess.TimeoutExpired:
        return CheckResult("Maven", False, "La préparation Maven a dépassé 5 minutes.")
    except OSError as error:
        return CheckResult("Maven", False, f"Impossible de lancer Maven : {error}")

    if result.returncode != 0:
        return CheckResult("Maven", False, "La préparation a échoué. → Consultez la sortie Maven.")

    return CheckResult("Maven", True, "Dépendances de test de ShopCart prêtes.")


def check_ollama_version() -> CheckResult:
    try:
        with httpx.Client(timeout=10, trust_env=False) as client:
            response = client.get("http://localhost:11434/api/version")
            response.raise_for_status()
    except httpx.RequestError:
        return CheckResult(
            "Ollama", False, "Ollama injoignable. → Vérifiez que le conteneur est démarré."
        )
    except httpx.HTTPStatusError as error:
        return CheckResult("Ollama", False, f"Erreur HTTP {error.response.status_code}.")

    try:
        version = response.json()["version"]
    except (ValueError, KeyError, TypeError):
        version = None

    match = re.fullmatch(r"(\d+)\.(\d+)\.\d+", version) if isinstance(version, str) else None
    if not match:
        return CheckResult("Ollama", False, "Le serveur a renvoyé une version illisible.")

    major, minor = map(int, match.groups())
    if (major, minor) < (0, 5):
        return CheckResult("Ollama", False, f"Version {version}. → Installez Ollama 0.5 ou plus.")

    return CheckResult("Ollama", True, f"Version {version}")
