import pandas as pd
import pytest
from pathlib import Path

from src.detection.base import BaseDetector, check, windows
from src.detection.entity_fusion import Fusion
from src.detection.gliner_detector import filter_candidates
from src.detection.hybrid_ai_detector import HybridAI
from src.detection.presidio_detector import MAP as PRESIDIO
from src.detection.xlmr_detector import MAP, aggregate
from src.evaluation.metrics import evaluate
from src.phase3.benchmark import model
from src.phase3.data import OUT, partition, subset
from src.phase3.optional import calibrate, select
from src.v2.common import load


@pytest.mark.parametrize(
    "text", ["", "Élie", "أمل، مرحبا", "À وهران 0555000000", "0555000000 0555000000"]
)
def test_interface(text):
    d = model("E2")
    assert isinstance(d, BaseDetector)
    assert d.detect_batch([text, "", text]) == [d.detect(text), [], d.detect(text)]
    for p in d.detect(text):
        assert text[p["start"] : p["end"]] == p["text"] and p["confidence"] is None


@pytest.mark.parametrize(
    "tags",
    [
        ("B-PER", "I-PER", "I-PER"),
        ("B-PER", "I-PER", "L-PER"),
        ("B-PER", "I-PER", "E-PER"),
    ],
)
def test_bio(tags):
    text = "Éva بن علي، Lyon"
    spans = aggregate(
        text,
        [
            (0, 1, tags[0], 0.8),
            (1, 3, tags[1], 0.7),
            (4, 10, tags[2], 0.9),
            (10, 11, "O", 1),
            (12, 16, "U-LOC", 0.99),
        ],
    )
    assert [s["text"] for s in spans] == ["Éva بن علي", "Lyon"]
    assert spans[0]["confidence"] == pytest.approx(0.8)


def test_repeated():
    assert len(aggregate("Ali Ali", [(0, 3, "B-PER", 1), (4, 7, "B-PER", 1)])) == 2
    assert not aggregate("UN", [(0, 2, "B-ORG", 1)])
    assert MAP == {"PER": "PERSON", "LOC": "LOCATION"}
    assert "DATE_TIME" not in PRESIDIO


def span(a, b, src="gliner", l="PERSON", score=0.35):
    return dict(
        start=a, end=b, text="Ana Ben"[a:b], source=src, label=l, confidence=score
    )


def test_priorities():
    f = Fusion()
    a, b = span(0, 7), span(0, 3, "regex", "PHONE", None)
    assert f.merge("Ana Ben", [a, b, b]) == [b]
    assert sum(f.conflicts.values()) == 2
    assert Fusion({}).merge("Ana Ben", [a, b]) == [a]
    assert Fusion().merge(
        "Ana Ben", [a, span(0, 7, "dictionary_normalized", "LOCATION")]
    ) == [a]
    assert filter_candidates("Ana Ben", [a], 0.4) == []
    with pytest.raises(ValueError):
        check("bad", [a])


def test_window_coverage():
    text = "é، أمل " * 300 + "Z" * 1000
    pieces = list(windows(text, 96, 32))
    assert pieces[-1][0] + len(pieces[-1][1]) == len(text)
    for (a, s), (b, _) in zip(pieces, pieces[1:]):
        assert a < b <= a + len(s) - 32 and s == text[a : a + len(s)]
    assert not list(windows(""))
    with pytest.raises(ValueError):
        list(windows("a", 20, 20))


@pytest.mark.skipif(
    not Path("results/phase3/partitions/calibration.txt").is_file()
    or not Path("results/phase3/partitions/reporting.txt").is_file(),
    reason="Frozen Phase 3 partition exports are not included in the public checkout",
)
def test_partitions():
    a, b = subset("calibration"), subset("reporting")
    assert len(a) == 1000 and len(b) == 4000
    for field in ["id", "template_id"]:
        assert not {x[field] for x in a} & {x[field] for x in b}
    assert partition(list(load("V2")))["calibration"] == a
    with pytest.raises(ValueError):
        subset("test")


@pytest.mark.skipif(
    not Path("results/phase3/partitions/calibration.txt").is_file(),
    reason="Frozen Phase 3 partition exports are not included in the public checkout",
)
def test_selection():
    for s in ("reporting", "challenge"):
        with pytest.raises(ValueError):
            calibrate(subset(s), [], set(), "E6", 0.2, "semantic")
    r = dict(unseen_recall=0.4, recall=0.2, precision=0.9, fpr=0.1, f1=0.3)
    assert select([dict(r, fpr=0.9), r]) == r


def test_only_text():
    calls = []

    class Spy(BaseDetector):
        supported = {"PERSON"}

        def detect(self, text):
            assert isinstance(text, str)
            calls.append(text)
            return []

    rows = [
        dict(
            id="secret", language="ar", document_type="opening", text="🌙", entities=[]
        )
    ]
    evaluate(HybridAI(Spy()), rows, "spy", {"PERSON"})
    assert calls == ["🌙"]


@pytest.mark.skipif(
    not Path("results/phase3/comparison/overall_metrics.csv").is_file(),
    reason="Generated Phase 3 comparison tables are not included in the public checkout",
)
def test_score_consistency():
    read = lambda k: pd.read_csv(OUT / "comparison" / f"{k}.csv")
    all_rows = read("overall_metrics").query("scope=='all'")
    gaps = read("generalization_metrics").query("group=='all'")
    for r in all_rows.itertuples():
        g = gaps[(gaps.dataset == r.dataset) & (gaps.experiment == r.experiment)].iloc[
            0
        ]
        assert r.tp + r.fn == g.seen_n + g.unseen_n == g.explicit_n + g.implicit_n
        assert r.tp == g.seen_tp + g.unseen_tp == g.explicit_tp + g.implicit_tp
