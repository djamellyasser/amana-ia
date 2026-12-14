import pytest

from src.data.validation import validate


def row():
    return dict(
        id="x",
        split="train",
        language="ar",
        document_type="loan",
        synthetic=True,
        template_id="a",
        text="🌙 ع ع",
        entities=[
            dict(start=i, end=i + 1, label="PERSON", text="ع", entity_id="PERSON_1")
            for i in [2, 4]
        ],
    )


def test_unicode():
    r = row()
    assert not validate(r)
    r["entities"].append(r["entities"][1])
    assert validate(r) == {"duplicate": 1, "overlap_or_order": 1}
    assert validate({})["missing_fields"]


@pytest.mark.parametrize(
    "field,value,issue",
    [
        ("start", -1, "offset"),
        ("end", 9, "offset"),
        ("label", "OTHER", "unknown"),
        ("text", "", "empty"),
        ("text", "b", "unicode_slice_mismatch"),
        ("entity_id", "PERSON_2", "identifier"),
    ],
)
def test_corruption(field, value, issue):
    r = row()
    r["entities"][1][field] = value
    assert validate(r)[issue]
