import pytest

from testmender.benchmark.public import CaseNotFound, ManifestInvalid, load_public


def test_load_public_reads_case_and_patch(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    case_dir = tmp_path / "benchmark" / "cases" / "C01"
    case_dir.mkdir(parents=True)

    (case_dir / "case.yaml").write_text(
        "id: C01\ntitle: Tarif de livraison\ncommit_message: Ajuster le seuil de livraison\n",
        encoding="utf-8",
    )
    patch = "@@ -1 +1 @@\n-50.00\r\n+60.00\r\n"
    (case_dir / "after.patch").write_bytes(patch.encode("utf-8"))

    case = load_public("C01")

    assert case.id == "C01"
    assert case.commit_message == "Ajuster le seuil de livraison"
    assert case.after_patch == patch


def test_missing_case(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    with pytest.raises(CaseNotFound):
        load_public("C01")


def test_patch_must_stay_inside_case_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cases_dir = tmp_path / "benchmark" / "cases"
    case_dir = cases_dir / "C01"
    case_dir.mkdir(parents=True)

    (cases_dir / "outside.patch").write_text("exemple", encoding="utf-8")
    (case_dir / "case.yaml").write_text(
        "id: C01\n"
        "title: Tarif de livraison\n"
        "commit_message: Ajuster le seuil\n"
        "after_patch: ../outside.patch\n",
        encoding="utf-8",
    )

    with pytest.raises(ManifestInvalid):
        load_public("C01")
