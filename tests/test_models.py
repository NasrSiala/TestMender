import pytest
from pydantic import ValidationError

from testmender.models import Case, Edit


def test_case_accepts_valid_id():
    case = Case(
        id="C01",
        title="Tarif de livraison",
        commit_message="Ajuster le seuil de livraison gratuite",
    )

    assert case.id == "C01"
    assert case.after_patch == "after.patch"


def test_case_rejects_id_with_one_digit():
    with pytest.raises(ValidationError) as error:
        Case(
            id="C1",
            title="Tarif de livraison",
            commit_message="Ajuster le seuil de livraison gratuite",
        )

    assert error.value.errors()[0]["loc"] == ("id",)


def test_edit_accepts_java_source():
    path = "src/main/java/tn/enis/shopcart/shipping/ShippingCalculator.java"
    edit = Edit(path=path, search="50.00", replace="60.00")

    assert edit.path == path


def test_edit_rejects_pom_file():
    with pytest.raises(ValidationError) as error:
        Edit(path="pom.xml", search="21", replace="17")

    assert error.value.errors()[0]["loc"] == ("path",)
