"""Exécution Maven, analyse Surefire et arrêt de l'arbre de processus."""

from __future__ import annotations

import os
import re
import signal
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from testmender.models import ExecStatus, Failure, TestExecution

_COMPILE = re.compile(r"\[ERROR\]\s+(.+?\.java):\[(\d+),(\d+)\]\s*(.*)")
_ENV_MARKERS = (
    "JAVA_HOME",
    "Could not resolve",
    "Non-resolvable",
    "Cannot access",
    "mvnw",
    "The system cannot find",
)


class EnvironmentError(Exception):
    """JDK, Maven ou dépendances indisponibles."""


def run_tests(
    workspace: Path,
    selector: str | None = None,
    timeout_s: int = 120,
    pit: bool = False,
) -> TestExecution:
    if pit:
        return _run_maven(workspace, ["-o", "-q", "pitest:mutationCoverage"], timeout_s, pit=True)
    goals = ["-o", "-q", "test"]
    if selector:
        goals.append(f"-Dtest={selector}")
    return _run_maven(workspace, goals, timeout_s, pit=False)


def pit_score(workspace: Path) -> float | None:
    report = workspace / "target" / "pit-reports" / "mutations.xml"
    if not report.exists():
        return None
    killed = 0
    total = 0
    for mutation in ET.parse(report).getroot().findall("mutation"):
        total += 1
        status = mutation.attrib.get("status", "")
        detected = mutation.attrib.get("detected", "")
        if status == "KILLED" or detected == "true":
            killed += 1
    if total == 0:
        return None
    return killed / total


def _run_maven(workspace: Path, goals: list[str], timeout_s: int, *, pit: bool) -> TestExecution:
    script = workspace / ("mvnw.cmd" if os.name == "nt" else "mvnw")
    if not script.exists():
        raise EnvironmentError(f"Maven Wrapper introuvable dans {workspace}")
    command = ["cmd", "/c", "mvnw.cmd", *goals] if os.name == "nt" else ["./mvnw", *goals]
    started = time.perf_counter()
    popen_kwargs: dict = {
        "cwd": workspace,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if os.name != "nt":
        popen_kwargs["start_new_session"] = True
    process = subprocess.Popen(command, **popen_kwargs)
    try:
        output, _ = process.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        _kill_tree(process)
        elapsed = int((time.perf_counter() - started) * 1000)
        return TestExecution(
            status=ExecStatus.TIMEOUT,
            tests_run=0,
            failures=[],
            compiler_output=(output or "")[:4000] if False else "",
            duration_ms=elapsed,
        )
    output = output or ""
    elapsed = int((time.perf_counter() - started) * 1000)
    if _looks_like_environment(output, process.returncode):
        raise EnvironmentError(output[-500:])
    compile_failures = _parse_compile(output)
    if compile_failures and process.returncode != 0:
        return TestExecution(
            status=ExecStatus.COMPILE_ERROR,
            tests_run=0,
            failures=compile_failures,
            compiler_output=output[:4000],
            duration_ms=elapsed,
        )
    tests_run, failures = _parse_surefire(workspace / "target" / "surefire-reports")
    if pit:
        score = pit_score(workspace)
        status = ExecStatus.PASS if process.returncode == 0 and score is not None else ExecStatus.FAIL
        return TestExecution(
            status=status,
            tests_run=tests_run,
            failures=failures,
            compiler_output=output[:4000],
            duration_ms=elapsed,
        )
    if process.returncode == 0 and not failures:
        status = ExecStatus.PASS
    elif failures:
        status = ExecStatus.FAIL
    else:
        status = ExecStatus.ENV_ERROR if process.returncode != 0 else ExecStatus.PASS
        if status is ExecStatus.ENV_ERROR:
            return TestExecution(
                status=ExecStatus.FAIL,
                tests_run=tests_run,
                failures=[
                    Failure(
                        test="maven#build",
                        kind="COMPILE",
                        message=output[-1500:] or "échec Maven",
                        trace=[],
                    )
                ],
                compiler_output=output[:4000],
                duration_ms=elapsed,
            )
    return TestExecution(
        status=status,
        tests_run=tests_run,
        failures=failures,
        compiler_output=output[:4000],
        duration_ms=elapsed,
    )


def _looks_like_environment(output: str, returncode: int | None) -> bool:
    if returncode == 0:
        return False
    lowered = output.lower()
    if "could not resolve" in lowered or "non-resolvable" in lowered:
        return True
    if "java_home" in lowered and "not found" in lowered:
        return True
    return False


def _parse_compile(output: str) -> list[Failure]:
    found: dict[str, Failure] = {}
    for match in _COMPILE.finditer(output):
        name = _fqcn(match.group(1))
        test_id = f"{name}#compile"
        if test_id in found:
            continue
        detail = match.group(4).strip()[:2000]
        found[test_id] = Failure(test=test_id, kind="COMPILE", message=detail, trace=[])
    return list(found.values())


def _fqcn(path: str) -> str:
    normalized = path.replace("\\", "/")
    for marker in ("src/test/java/", "src/main/java/"):
        if marker in normalized:
            relative = normalized.split(marker, 1)[1]
            return relative[: -len(".java")].replace("/", ".")
    return Path(normalized).stem


def _parse_surefire(report_dir: Path) -> tuple[int, list[Failure]]:
    if not report_dir.exists():
        return 0, []
    tests = 0
    failures: list[Failure] = []
    seen: set[str] = set()
    for path in sorted(report_dir.glob("TEST-*.xml")):
        root = ET.parse(path).getroot()
        suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
        for suite in suites:
            tests += int(suite.attrib.get("tests") or 0)
            for case in suite.findall("testcase"):
                node = case.find("failure")
                kind: str = "ASSERTION"
                if node is None:
                    node = case.find("error")
                    kind = "EXCEPTION"
                if node is None:
                    continue
                test_id = f"{case.attrib.get('classname', '')}#{case.attrib.get('name', '')}"
                if test_id in seen:
                    continue
                seen.add(test_id)
                message = (node.attrib.get("message") or "").strip()
                if not message:
                    message = (node.text or "").strip().splitlines()[0] if node.text else ""
                trace = [line.rstrip() for line in (node.text or "").splitlines() if line.strip()][:30]
                failures.append(
                    Failure(test=test_id, kind=kind, message=message[:2000], trace=trace)  # type: ignore[arg-type]
                )
    return tests, failures


def _kill_tree(process: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(process.pid)],
            capture_output=True,
            check=False,
        )
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            process.kill()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
