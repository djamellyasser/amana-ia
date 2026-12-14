import pytest

from src.detection.regex_detector import RegexDetector


@pytest.mark.parametrize(
    "prefix,value,label",
    [
        ("🌙 عمري ", "32 سنة", "AGE"),
        ("3omri = ", "28 3am", "AGE"),
        ("né(e) le : ", "01.02.1999", "DATE_OF_BIRTH"),
        ("تاريخ ميلادي ", "1999-02-01", "DATE_OF_BIRTH"),
        ("solde تاعي ", "12 000 DA", "BALANCE"),
        ("نخلص فالشهر ", "٤٠٠٠٠ دج", "SALARY"),
        ("CCP ", "12345678 clé 42", "CCP"),
        ("RIB ", "0123 4567 8901 2345 6789", "RIB"),
        ("Contact ", "name@example.org", "EMAIL"),
        ("tél. ", "0555-00-00-00", "PHONE"),
        ("num ta3i ", "+213 555 000 000", "PHONE"),
        ("الهاتف ", "00213 5 55 00 00 00", "PHONE"),
    ],
)
def test_span(prefix, value, label):
    assert RegexDetector().detect(prefix + value + ".") == [
        dict(
            text=value,
            label=label,
            start=len(prefix),
            end=len(prefix + value),
            source="regex",
        )
    ]


def test_repeated():
    assert len(RegexDetector().detect("0555000000 et 0555000000")) == 2


def test_negatives():
    assert not RegexDetector().detect(
        "مدة القرض 35 سنة. RIB? Référence 12345678. opération 01/01/2000"
    )


def test_context():
    text = "RIP 0000 0000 0000 0000 0000"
    assert [e["label"] for e in RegexDetector().detect(text)] == ["RIP"]
    assert RegexDetector(mode="E1").detect(text)[0]["label"] == "CARD_NUMBER"
