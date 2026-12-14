import hashlib
import json
from decimal import Decimal
from pathlib import Path

import joblib
import pytest

from src.phase4.adaptive_hybrid_detector import AdaptiveHybridDetector
from src.phase4.candidate_audit import LABELS, K, R, cached, pd, subset
from src.phase4.financial.amount_detector import detect
from src.phase4.financial.context_extractor import context
from src.phase4.financial.role_classifier import rule
from src.phase4.full_label_fusion import fuse
from src.phase4.structured.identifier_detector import detect as ids
from src.phase4.threshold_calibration import inputs


@pytest.mark.parametrize(
    "value,n",
    [
        ("85000 DA", 85000),
        ("85 000 DA", 85000),
        ("85.000 DA", 85000),
        ("85,000 DZD", 85000),
        ("49 785,10 DA", "49785.10"),
        ("120000.50 DZD", "120000.50"),
        ("75 ألف دينار", 75000),
        ("85000 دج", 85000),
        ("مليون دينار", 1000000),
        ("85 mille dinars", 85000),
        ("2 millions de dinars", 2000000),
        ("7 ملاين سنتيم", 7000000),
        ("7 mlayen santim", 7000000),
        ("٨٥٬٠٠٠٫٣٠ دج", "85000.30"),
        ("DA 450", 450),
    ],
)
def test_money(value, n):
    t = "☀️ مرحبا " + value + "!"
    (e,) = detect(t)
    assert (
        e["value"] == Decimal(n)
        and t[e["start"] : e["end"]] == value
        and e["label"] == "MONEY"
    )


@pytest.mark.parametrize(
    "t",
    [
        "",
        "20 ans",
        "01/05/2000",
        "123 456",
        "Réf 123456 DA",
        "06 52 24 41 22",
        "85 mille",
        "CARTE 1234567890123456",
    ],
)
def test_negative(t):
    assert not detect(t)


@pytest.mark.parametrize(
    "cue,label",
    [
        ("Je gagne", "SALARY"),
        ("Mon solde est de", "BALANCE"),
        ("Je souhaite emprunter", "LOAN_AMOUNT"),
        ("J’ai transféré", "TRANSACTION_AMOUNT"),
        ("B9ali", "BALANCE"),
        ("نخلص", "SALARY"),
        ("prix", "OTHER"),
    ],
)
def test_rule(cue, label):
    t = cue + " 85000 DA."
    assert rule(context(t, detect(t), 0, 5)) == label


def test_multi():
    t = "Je gagne 85000 DA et mon solde est de 85000 DA."
    p = detect(t)
    assert len(p) == 2 and p[0]["end"] < p[1]["start"]
    for i, label in enumerate(["SALARY", "BALANCE"]):
        x = context(t, p, i, 20)
        assert "85000" not in x and "<OTHER_MONEY>" in x and rule(x) == label


@pytest.mark.parametrize(
    "t,label",
    [
        ("مدة القرض 35 سنة", None),
        ("عندي 35 سنة", "AGE"),
        ("تاريخ الميلاد 12-12-1990", "DATE_OF_BIRTH"),
        ("Date 01/05/2001", None),
        ("né le 31/02/1995", None),
        ("carte 1234.1234.1234.1234", "CARD_NUMBER"),
        ("RIB 1234 1234 1234 1234 1234", "RIB"),
        ("RIP 12345678901234567890", "RIP"),
        ("carte 1234 1234 1234 1234 1234", None),
        ("NIN 123456789012345678", "NIN"),
        ("NIF 123456789012345", "NIF"),
        ("CCP 12345678 clé 01", "CCP"),
        ("tél +213 (0)555-44-33-22", "PHONE"),
        ("رقم البطاقة 1234،1234،1234،1234", "CARD_NUMBER"),
    ],
)
def test_ids(t, label):
    assert [e["label"] for e in ids(t)] == ([label] if label else [])


def entity(l="PERSON", s="gliner", a=0, b=3):
    return dict(start=a, end=b, label=l, source=s, confidence=0.8)


@pytest.mark.parametrize("label", LABELS)
def test_open(label):
    x = entity(label)
    assert fuse("abc", [x]) == [x]


def test_rejections():
    x = entity()
    items = [x, x, entity("AGE"), entity(a=1, b=4), entity("bank"), entity(b=20)]
    r = []
    assert fuse("abcd", items, rejected=r) == [items[2]]
    assert {why for e, why in r} == {
        "CONFLICT",
        "OVERLAP",
        "UNSUPPORTED_LABEL",
        "INVALID_FORMAT",
    }
    r = []
    assert fuse("abc", [x, x], rejected=r) == [x] and r[0][1] == "DUPLICATE"
    assert not fuse("abc", [x], thresholds={"PERSON": 0.9})
    assert fuse("abc", [x, entity(s="regex")])[0]["source"] == "regex"
    assert fuse("abc", [x, entity(s="cue")], "b")[0]["source"] == "cue"


@pytest.mark.skipif(
    not Path("results/phase3/partitions/calibration.txt").is_file(),
    reason="Phase 3 partition exports are not included in the public checkout",
)
def test_isolation():
    with pytest.raises(AssertionError):
        inputs([])
    with pytest.raises(ValueError):
        subset("test")
    assert not set(r["id"] for r in subset("calibration")) & set(
        r["id"] for r in subset("reporting")
    )


@pytest.mark.skipif(
    not Path("results/phase3b/446269bb8794280d/predictions/E6B_calibration_raw.jsonl").is_file(),
    reason="Phase 3B prediction exports are not included in the public checkout",
)
def test_compatibility():
    rows = subset("calibration")
    assert len(cached("E6B", "calibration", rows, True)) == 1000
    with pytest.raises(AssertionError):
        cached("E6B", "calibration", rows[::-1], True)


@pytest.mark.skipif(
    not Path("results/phase3b/446269bb8794280d/experiment_manifest.json").is_file(),
    reason="Phase 3B integrity manifest is not included in the public checkout",
)
def test_integrity():
    for k, h in json.load(open(K / "experiment_manifest.json"))["files"].items():
        assert hashlib.sha256((K / k).read_bytes()).hexdigest() == h


@pytest.mark.skipif(
    not Path("models/phase4/financial_role_pipeline.joblib").is_file(),
    reason="The fitted Phase 4 classifier is a local artifact, not a public deliverable",
)
def test_live_and_serialization(tmp_path):
    d = AdaptiveHybridDetector()
    with pytest.raises(RuntimeError):
        d.detect("")

    class Stub:
        def candidates(self, t):
            return []

    d.adapter = Stub()
    assert d.detect_batch(["", "Bonjour"]) == [[], []]
    t = "Je gagne 85000 DA."
    assert d.detect(t) == d.detect_from_candidates(t, [])
    assert d.detect(t)[0]["confidence"] is None
    path = tmp_path / "roundtrip.joblib"
    joblib.dump(d.classifier, path)
    assert joblib.load(path).predict(["test"])[0] == d.classifier.predict(["test"])[0]


@pytest.mark.skipif(
    not Path("results/phase4/ablation_results.csv").is_file()
    or not Path("results/phase4/candidate_flow.csv").is_file(),
    reason="Generated Phase 4 result tables are not included in the public checkout",
)
def test_reconciliation():
    df = pd.read_csv(R / "ablation_results.csv")
    for _, r in df.iterrows():
        assert r.fn == r.partial + r["wrong type"] + r.uncovered
    f = pd.read_csv(R / "candidate_flow.csv")
    assert (
        f.E6B == f.source_policy + f.retained + f.conflict + f.overlap + f.duplicate
    ).all()


def test_sealed_guard():
    from src.phase4.check import guard

    for folder in ("data", "data_v2"):
        with pytest.raises(PermissionError):
            guard("open", (folder + "/test.jsonl",))


@pytest.mark.skipif(
    not Path("kaggle_phase3b/export_manifest.json").is_file()
    or not Path("challenge_v2/challenge_dev.jsonl").is_file(),
    reason="The Phase 3B export manifest and challenge development input are excluded",
)
def test_train_dev_identity():
    m = json.load(open("kaggle_phase3b/export_manifest.json"))
    for k in [
        "data_v2/train.jsonl",
        "data_v2/dev.jsonl",
        "challenge_v2/challenge_dev.jsonl",
    ]:
        assert (
            hashlib.sha256(Path(k).read_bytes()).hexdigest() == m["files"][k]["sha256"]
        )
