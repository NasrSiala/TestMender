import subprocess

import pytest

from testmender.benchmark.materialize import PatchDoesNotApply, materialize


@pytest.mark.parametrize(
    ("stage", "expected"),
    [("before", "50.00\n"), ("after", "60.00\n")],
)
def test_materialize_selects_stage(tmp_path, monkeypatch, stage, expected):
    monkeypatch.chdir(tmp_path)

    # Un ShopCart miniature suffit pour tester l’application du patch.
    shopcart = tmp_path / "sut" / "shopcart"
    shopcart.mkdir(parents=True)
    original = shopcart / "threshold.txt"
    original.write_bytes(b"50.00\n")

    case_dir = tmp_path / "benchmark" / "cases" / "C01"
    case_dir.mkdir(parents=True)
    (case_dir / "case.yaml").write_text(
        "id: C01\ntitle: Tarif de livraison\ncommit_message: Ajuster le seuil de livraison\n",
        encoding="utf-8",
    )
    (case_dir / "after.patch").write_bytes(
        b"diff --git a/threshold.txt b/threshold.txt\n"
        b"index 22f33e3..57bab83 100644\n"
        b"--- a/threshold.txt\n"
        b"+++ b/threshold.txt\n"
        b"@@ -1 +1 @@\n"
        b"-50.00\n"
        b"+60.00\n"
    )

    destination = tmp_path / "workspace"
    workspace = materialize("C01", stage, destination)

    assert workspace.stage == stage
    assert (destination / "threshold.txt").read_text() == expected
    assert original.read_text() == "50.00\n"
    diff = subprocess.run(
        ["git", "diff", "--no-color", "--abbrev=7", "before", "after"],
        cwd=destination,
        capture_output=True,
        check=True,
    )

    assert diff.stdout == (case_dir / "after.patch").read_bytes()


def test_incompatible_patch_leaves_no_workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    shopcart = tmp_path / "sut" / "shopcart"
    shopcart.mkdir(parents=True)
    original = shopcart / "threshold.txt"
    original.write_bytes(b"50.00\n")

    case_dir = tmp_path / "benchmark" / "cases" / "C01"
    case_dir.mkdir(parents=True)
    (case_dir / "case.yaml").write_text(
        "id: C01\ntitle: Livraison\ncommit_message: Ajuster le seuil\n",
        encoding="utf-8",
    )
    (case_dir / "after.patch").write_bytes(
        b"--- a/threshold.txt\n+++ b/threshold.txt\n@@ -1 +1 @@\n-40.00\n+60.00\n"
    )

    destination = tmp_path / "workspace"
    with pytest.raises(PatchDoesNotApply):
        materialize("C01", "after", destination)

    assert original.read_bytes() == b"50.00\n"
    assert not destination.exists()
