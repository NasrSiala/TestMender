from unittest.mock import patch

from typer.testing import CliRunner

from testmender.cli import app
from testmender.doctor import CheckResult

runner = CliRunner()


def test_live_reports_missing_model():
    missing = CheckResult("Modèle Ollama", False, "Le modèle demandé est absent.")
    with patch("testmender.cli.iter_checks", return_value=[missing]) as check:
        result = runner.invoke(app, ["doctor", "--mode", "live"])

    check.assert_called_once_with("live")
    assert result.exit_code == 3
    assert "✗ Modèle Ollama" in result.output
    assert "Le modèle demandé est absent." in result.output


def test_replay_reports_ready():
    ready = CheckResult("Maven", True, "Vérification hors ligne réussie.")
    with patch("testmender.cli.iter_checks", return_value=[ready]) as check:
        result = runner.invoke(app, ["doctor", "--mode", "replay"])

    check.assert_called_once_with("replay")
    assert result.exit_code == 0
    assert "Environnement prêt (mode replay)" in result.output


def test_prefetch_prepares_maven_before_checks():
    steps = []

    def prepare():
        steps.append("prefetch")
        return CheckResult("Maven", True, "Dépendances prêtes.")

    def diagnose(mode):
        steps.append(mode)
        return [CheckResult("Maven", True, "Vérification hors ligne réussie.")]

    with (
        patch("testmender.cli.prefetch_maven", side_effect=prepare),
        patch("testmender.cli.iter_checks", side_effect=diagnose),
    ):
        result = runner.invoke(app, ["doctor", "--mode", "replay", "--prefetch"])

    assert result.exit_code == 0
    assert steps == ["prefetch", "replay"]
    assert "Environnement prêt (mode replay)" in result.output


def test_prefetch_failure_stops_doctor():
    failure = CheckResult("Maven", False, "La préparation a échoué.")

    with (
        patch("testmender.cli.prefetch_maven", return_value=failure),
        patch("testmender.cli.iter_checks") as diagnose,
    ):
        result = runner.invoke(app, ["doctor", "--mode", "replay", "--prefetch"])

    assert result.exit_code == 3
    assert "La préparation a échoué." in result.output
    diagnose.assert_not_called()
