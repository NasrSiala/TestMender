import subprocess

from typer.testing import CliRunner

from testmender.benchmark.authoring import capture_after, new_case
from testmender.benchmark.public import load_public
from testmender.cli import app


def test_new_case_creates_workspace_with_initial_commit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    source = tmp_path / "sut" / "shopcart" / "src" / "price.txt"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"50\n")

    workspace = new_case("C01")

    assert workspace == tmp_path / "work" / "cases" / "C01"
    assert (workspace / "src" / "price.txt").read_bytes() == b"50\n"

    saved = subprocess.run(
        ["git", "show", "HEAD:src/price.txt"],
        cwd=workspace,
        capture_output=True,
        check=True,
    )
    assert saved.stdout == b"50\n"


def test_capture_after_saves_a_reusable_public_case(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)
    source = tmp_path / "sut" / "shopcart" / "src" / "price.txt"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"50\n")

    workspace = new_case("C01")
    (workspace / "src" / "price.txt").write_bytes(b"60\n")

    capture_after("C01", "Ajuster le seuil de livraison")

    case = load_public("C01")
    assert case.commit_message == "Ajuster le seuil de livraison"
    assert "diff --git a/src/price.txt b/src/price.txt" in case.after_patch
    assert "-50\n+60\n" in case.after_patch
    assert source.read_bytes() == b"50\n"


def test_capture_fix_compares_with_after(tmp_path, monkeypatch):
    from testmender.benchmark.authoring import capture_fix

    monkeypatch.chdir(tmp_path)
    source = tmp_path / "sut" / "shopcart" / "src" / "price.txt"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"50\n")

    workspace = new_case("C01")
    price = workspace / "src" / "price.txt"

    price.write_bytes(b"60\n")
    capture_after("C01", "Changer le tarif")

    price.write_bytes(b"55\n")
    fix_path = capture_fix("C01")

    assert fix_path == tmp_path / "benchmark" / "truth" / "C01" / "fix.patch"
    assert b"-60\n+55\n" in fix_path.read_bytes()
    assert source.read_bytes() == b"50\n"


def test_capture_sentinel_starts_from_after(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)
    source = tmp_path / "sut/shopcart/src/main/java/Shipping.java"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"class Shipping { int threshold = 50; }\n")

    workspace = new_case("C01")
    shipping = workspace / "src/main/java/Shipping.java"

    shipping.write_bytes(b"class Shipping { int threshold = 60; }\n")
    capture_after("C01", "Ajuster le seuil")

    shipping.write_bytes(b"class Shipping { int threshold = 61; }\n")
    corrected_test = workspace / "src/test/java/ShippingTest.java"
    corrected_test.parent.mkdir(parents=True)
    corrected_test.write_bytes(b"class ShippingTest {}\n")

    result = CliRunner().invoke(app, ["case", "capture", "C01", "--stage", "sentinel:S1"])

    assert result.exit_code == 0, result.output
    assert "1 fichier, +1 / -1 lignes" in result.output
    patch = (tmp_path / "benchmark/truth/C01/sentinels/S1.patch").read_bytes()
    assert b"-class Shipping { int threshold = 60; }" in patch
    assert b"+class Shipping { int threshold = 61; }" in patch
    assert b"ShippingTest.java" not in patch


def test_replace_after_requires_confirmation(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "sut/shopcart/src/price.txt"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"50\n")

    price = new_case("C01") / "src/price.txt"
    price.write_bytes(b"60\n")
    patch = capture_after("C01", "Premier seuil")
    first_patch = patch.read_bytes()

    price.write_bytes(b"65\n")
    command = ["case", "capture", "C01", "--stage", "after"]
    runner = CliRunner()

    # Entrée à la confirmation : conserver la capture à 60.
    refused = runner.invoke(app, command, input="Nouveau seuil\n\n")
    assert "Remplacer la capture after" in refused.output
    assert refused.exit_code == 1
    assert patch.read_bytes() == first_patch
    assert load_public("C01").commit_message == "Premier seuil"

    # Accord explicite : enregistrer la nouvelle capture à 65.
    accepted = runner.invoke(app, command, input="Nouveau seuil\ny\n")
    assert accepted.exit_code == 0, accepted.output
    assert b"-50\n+65\n" in patch.read_bytes()
    assert load_public("C01").commit_message == "Nouveau seuil"
