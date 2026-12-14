import pytest

from src.phase5.demo import interact, write
from src.phase5.evaluate import exposure, simulate
from src.phase5.replay import detector, fixtures
from src.phase5.review import FIN, LABELS, Review, Span


def test_repeats_collision_isolation(tmp_path):
    text = "[PERSON_1] Ada Ada Ada"
    a = Review(text)
    for i, g in [(11, 2), (15, 2), (19, 3)]:
        a.add(Span(i, i + 3, "PERSON", g))
    a.approve()
    assert a.export() == "[PERSON_1] [PERSON_2] [PERSON_2] [PERSON_3]"
    b = Review("Ada Ada")
    b.add(Span(0, 3, "PERSON"))
    b.add(Span(4, 7, "PERSON"))
    b.approve()
    assert b.export() == "[PERSON_1] [PERSON_2]"
    assert a.export().endswith("[PERSON_3]")
    path = tmp_path / "out"
    write(b, path)
    assert list(tmp_path.iterdir()) == [path]
    assert path.read_bytes() == b"[PERSON_1] [PERSON_2]"
    with pytest.raises(FileExistsError):
        write(a, path)


def test_approval(tmp_path):
    a = Review("Ada 10 DA")
    for change in [
        lambda: a.add(Span(0, 3, "PERSON")),
        lambda: a.edit(0, Span(0, 2, "PERSON")),
        lambda: a.edit(0, Span(0, 2, "ADDRESS")),
        lambda: a.set_policy("financial"),
        lambda: a.remove(0),
        lambda: a.replace_document("Next"),
    ]:
        a.approve()
        change()
        a.preview()
        assert not a.approved
        with pytest.raises(PermissionError):
            write(a, tmp_path / "invalid")
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "a,b", [(-1, 1), (0, 0), (1, 0), (0, 9), (True, 2), (0, 1), (2, 3), (3, 5)]
)
def test_invalid_unicode(a, b):
    with pytest.raises(ValueError):
        Review("e\u0301👩‍💻").add(Span(a, b, "PERSON"))


def test_offsets():
    t = "👩‍💻، آمال\nمثال."
    a = Review(t)
    i = t.index("آ")
    a.add(Span(i, i + 4, "PERSON"))
    a.add(Span(0, 3, "ADDRESS"))
    a.approve()
    assert a.export() == "[ADDRESS_1]، [PERSON_1]\nمثال."
    with pytest.raises(ValueError):
        Review("X", [dict(start=0, end=1, label="PERSON", text="Y")])
    with pytest.raises(ValueError):
        Review("\ud800")


def test_overlap():
    a = Review("abcde")
    a.add(Span(1, 4, "PERSON"))
    a.add(Span(2, 5, "ADDRESS"))
    with pytest.raises(ValueError):
        a.approve()
    with pytest.raises(ValueError):
        a.preview()
    a.edit(0, Span(0, 2, "PERSON"))
    a.approve()
    assert a.export() == "[PERSON_1][ADDRESS_1]"


@pytest.mark.parametrize("label", sorted(LABELS))
def test_policy(label):
    a = Review("10 DA", [dict(start=0, end=5, label=label)])
    for policy in ["full", "complaint", "financial"]:
        a.set_policy(policy)
        a.approve()
        assert (a.export() == "10 DA") == (policy == "financial" and label in FIN)
    with pytest.raises(ValueError):
        a.set_policy("unsafe")
    with pytest.raises(ValueError):
        a.add(Span(0, 1, "MONEY"))


def test_fail_closed():
    a = Review("1234567890123456", [dict(start=0, end=16, label="SALARY")], "financial")
    a.approve()
    assert a.export() == "[SALARY_1]"


def test_exposure():
    gold = [Span(0, 4, "PERSON"), Span(5, 7, "AGE"), Span(10, 13, "ADDRESS")]
    counts = exposure(gold, [Span(1, 3, "PERSON"), Span(5, 7, "OTHER")])
    assert counts["covered"] == counts["partial"] == counts["untouched"] == 1
    assert counts["visible_chars"] == 5


def test_dialog_simulation(tmp_path, monkeypatch):
    commands = iter(
        [
            "remove 1",
            "add 0 2 ADDRESS",
            "edit 1 0 3 PERSON 1",
            "APPROVE",
            "YES",
            "add 4 7 PERSON 1",
            "export",
            "APPROVE",
            "YES",
            "export",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(commands))
    path = tmp_path / "protected"
    interact(Review("Ada Ada", [dict(start=0, end=3, label="AGE")]), [], path)
    assert path.read_text() == "[PERSON_1] [PERSON_1]"


def test_fictional_demo_simulated_addition():
    with pytest.raises(ValueError):
        fixtures("test")
    row, n = fixtures("challenge")[0]
    d = detector()
    a = Review(row["text"], d.detect_from_candidates(row["text"], n))
    assert not any(e.label == "CARD_NUMBER" for e in a.spans)
    a.approve()
    simulate(a)
    assert not a.approved
    a.approve()
    assert "[CARD_1]" in a.export()
