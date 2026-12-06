import pytest

from testmender.benchmark.groundtruth import load_truth, materialize_truth
from testmender.benchmark.public import CaseNotFound


def test_missing_truth_reports_case_id(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    with pytest.raises(CaseNotFound, match="C01"):
        load_truth("C01")


def test_load_truth_reads_valid_case(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    case_dir = tmp_path / "benchmark" / "truth" / "C01"
    case_dir.mkdir(parents=True)

    (case_dir / "truth.yaml").write_text(
        "id: C01\n"
        "label: REAL_BUG\n"
        "change_type: BOUNDARY_CONDITION\n"
        "rationale: Dans cet exemple, la borne incluse est traitée comme exclue.\n"
        "oracle_tests: [oracle/ExampleTest.java]\n"
        "expected_failing_tests: [ExampleTest.test_boundary]\n"
        "difficulty: EASY\n"
        "authors: [A]\n",
        encoding="utf-8",
    )

    truth = load_truth("C01")

    assert truth.id == "C01"
    assert truth.label.value == "REAL_BUG"
    assert truth.change_type.value == "BOUNDARY_CONDITION"


@pytest.mark.parametrize(
    ("stage", "expected"),
    [("fix", "55\n"), ("sentinel:S1", "61\n")],
)
def test_materialize_private_stage(tmp_path, monkeypatch, stage, expected):

    monkeypatch.chdir(tmp_path)
    shopcart = tmp_path / "sut" / "shopcart"
    shopcart.mkdir(parents=True)
    original = shopcart / "price.txt"
    original.write_bytes(b"50\n")

    public_dir = tmp_path / "benchmark" / "cases" / "C01"
    public_dir.mkdir(parents=True)
    (public_dir / "case.yaml").write_text(
        "id: C01\ntitle: Tarif\ncommit_message: Ajuster le tarif\n",
        encoding="utf-8",
    )
    (public_dir / "after.patch").write_bytes(
        b"--- a/price.txt\n+++ b/price.txt\n@@ -1 +1 @@\n-50\n+60\n"
    )

    private_dir = tmp_path / "benchmark" / "truth" / "C01"
    private_dir.mkdir(parents=True)
    (private_dir / "truth.yaml").write_text(
        "id: C01\nlabel: REAL_BUG\nchange_type: WRONG_FIELD\n"
        "rationale: Le calcul utilise le mauvais tarif.\n"
        "oracle_tests: [oracle/PriceTest.java]\n"
        "expected_failing_tests: [PriceTest.test_price]\n"
        "sentinels:\n"
        "  - id: S1\n"
        "    patch: sentinels/S1.patch\n"
        "    description: Appliquer un tarif incorrect.\n"
        "difficulty: EASY\nauthors: [A]\n",
        encoding="utf-8",
    )
    (private_dir / "fix.patch").write_bytes(
        b"--- a/price.txt\n+++ b/price.txt\n@@ -1 +1 @@\n-60\n+55\n"
    )

    sentinel_dir = private_dir / "sentinels"
    sentinel_dir.mkdir()
    (sentinel_dir / "S1.patch").write_bytes(
        b"--- a/price.txt\n+++ b/price.txt\n@@ -1 +1 @@\n-60\n+61\n"
    )

    workspace = materialize_truth("C01", stage, tmp_path / "workspace")

    assert workspace.stage == stage
    assert (workspace.path / "price.txt").read_text() == expected
    assert original.read_text() == "50\n"
