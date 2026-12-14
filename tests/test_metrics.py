import pytest

from src.evaluation.error_analysis import errors
from src.evaluation.metrics import evaluate, match, metrics


def span(i=0, j=3, l="AGE"):
    return dict(start=i, end=j, label=l)


def test_one_to_one():
    assert [c.total() for c in match([span()], [span(), span()])] == [1, 1, 0]
    assert [c.total() for c in match([], [])] == [0, 0, 0]
    assert [c.total() for c in match([span()], [])] == [0, 0, 1]
    assert [c.total() for c in match([], [span()])] == [0, 1, 0]
    assert metrics(0, 0, 0)["f1"] is None
    assert metrics(2, 1, 2)["f1"] == pytest.approx(4 / 7)


@pytest.mark.parametrize(
    "p,category",
    [
        (span(j=2), "partial detection"),
        (span(j=4), "incorrect boundary"),
        (span(l="PHONE"), "incorrect entity type"),
    ],
)
def test_mismatch(p, category):
    tp, fp, fn = match([span()], [p])
    assert not tp and fn and fp
    assert next(errors(fn, fp))[0] == category


def test_scopes():
    class Fake:
        def detect(self, text):
            assert isinstance(text, str)
            return [span()]

    rows = [
        dict(language="fr", document_type="loan", text="abc def", entities=g)
        for g in [[], [span(), span(4, 7, "PERSON")]]
    ]
    all_labels, limited = evaluate(Fake(), rows, "fake", {"AGE"})["overall_metrics"]
    assert all_labels["negative_fpr"] == 1 and all_labels["recall"] == 0.5
    assert limited["recall"] == 1 and limited["macro_f1"] == pytest.approx(2 / 3)
