import csv
import json
import random
import re
from collections import Counter
from decimal import Decimal
from hashlib import sha256

import pytest

from src.data.loader import ROOT
from src.detection.dictionary_detector import DictionaryDetector, resolve
from src.detection.hybrid_dictionary_detector import HybridDictionaryDetector
from src.v2 import generate
from src.v2.audit import check_age
from src.v2.benchmark import stratify
from src.v2.challenge import agreement
from src.v2.common import CHALLENGE, DATA, load, validate
from src.v2.finance import amount
from src.v2.lexicon import POOLS, inventory


def test_immutable():
    for line in (ROOT / "docs/v2/phase1.sha256").read_text("utf8").splitlines():
        expected, path = line.split("  ")
        assert "test.jsonl" not in path
        source = ROOT / path
        if source.is_file():
            assert sha256(source.read_bytes()).hexdigest() == expected
        else:
            assert path.startswith("results/"), f"Missing published source artifact: {path}"


@pytest.mark.parametrize("version", ["V1", "V2", "challenge"])
def test_sealed(version):
    with pytest.raises(ValueError):
        next(load(version, "test"))


def test_seeded_release(tmp_path, monkeypatch):
    expected = json.loads((DATA / "manifest.json").read_text("utf8"))
    monkeypatch.setattr(generate, "DATA", tmp_path)
    assert generate.generate() == expected
    for name in ["train", "dev"]:
        for suffix in [".jsonl", ".meta.jsonl"]:
            original = DATA / (name + suffix)
            assert (
                sha256(original.read_bytes()).digest()
                == sha256((tmp_path / original.name).read_bytes()).digest()
            )


def test_families():
    for k in POOLS["train"]:
        families = [{x for x, _ in pool[k]} for pool in POOLS.values()]
        assert sum(map(len, families)) == len(set.union(*families))
    assert inventory()["first"] >= 300 and inventory()["family"] >= 300
    assert inventory()["jobs"] >= 80 and inventory()["geographies"] >= 58


def test_release():
    ids = set()
    cues = set()
    trained = set()
    cross = Counter()
    for split, n in [("train", 40000), ("dev", 5000)]:
        negative = 0
        for row, meta in zip(load("V2", split), load("V2", split, True), strict=True):
            assert row["id"] == meta["id"] and row["id"] not in ids
            ids.add(row["id"])
            assert not validate(row) and check_age(row["entities"])
            assert not set(row) & {
                "contexts",
                "cue_partition",
                "style",
                "lexical_partition",
            }
            if not row["entities"]:
                negative += 1
                assert not meta["contexts"] and "@" not in row["text"]
            roles = {}
            for e, m in zip(row["entities"], meta["contexts"], strict=True):
                if e["label"] == "LOAN_AMOUNT":
                    assert row["document_type"] == "loan"
                if split == "train":
                    cues.add(m["cue"])
                    trained.add((e["label"], e["text"]))
                else:
                    assert (m["cue"] in cues) == (meta["cue_partition"] == "train")
                    if m["family"]:
                        familiar = (e["label"], e["text"]) in trained
                        assert familiar == (meta["lexical_partition"] == "train")
                        if e["label"] == "PERSON":
                            cross[familiar, m["cue"] in cues] += 1
                if m["role"] in ("PERSON", "OTHER"):
                    assert roles.setdefault(m["role"], e["text"]) == e["text"]
            if "OTHER" in roles:
                assert roles["OTHER"] != roles["PERSON"]
        assert negative == n * 0.12
    assert len(ids) == 45000 and len(cross) == 4 and min(cross.values()) > 500
    assert sum(v for (seen, _), v in cross.items() if not seen) >= cross.total() / 2


@pytest.mark.parametrize("ar", [True, False])
def test_amount(ar):
    r = random.Random(42)
    for _ in range(500):
        text, minor = amount(r, 0, 150000, ar)
        n = Decimal(re.sub(r"[^0-9.,]", "", text).replace(",", "."))
        factor = (
            100000
            if "mille" in text or "ألف" in text
            else 1
            if "centimes" in text or "سنتيم" in text
            else 100
        )
        assert n * factor == minor


def fit(*pairs, normalized=False):
    return DictionaryDetector(
        [dict(split="train", entities=[dict(label=l, text=t) for l, t in pairs])],
        normalized,
    )


def test_dictionary():
    det = fit(("PERSON", "Ben Ali"), ("LOCATION", "Ali"))
    assert [h["text"] for h in det.detect("Ben Ali, Ali Alif")] == ["Ben Ali", "Ali"]
    assert not fit(("LOCATION", "Ali"), ("PERSON", "Ali")).detect("Ali")
    with pytest.raises(ValueError):
        DictionaryDetector([dict(split="dev")])


def test_unicode_original():
    det = fit(("LOCATION", "Sétif"), ("PERSON", "أمين بن علي"), normalized=True)
    s = "🌙 SETIF أمِين  بن علي"
    hits = det.detect(s)
    assert [s[h["start"] : h["end"]] for h in hits] == ["SETIF", "أمِين  بن علي"]


def test_fusion():
    det = HybridDictionaryDetector(fit(("LOCATION", "Alger")))
    hits = det.detect("Alger 0555000000")
    assert [h["source"] for h in hits] == ["dictionary_exact", "regex"]
    shorter = dict(hits[1], start=0, end=2)
    assert resolve([hits[0], shorter, hits[0]]) == [hits[0]]
    assert resolve([hits[0], shorter], "regex") == [shorter]


def test_gaps():
    e = dict(start=0, end=1, label="PERSON", text="a")
    a = stratify(
        [dict(entities=[e, dict(e, start=2, end=3, text="b")])],
        [[e]],
        [[dict(kind="explicit"), dict(kind="implicit")]],
        {"PERSON": {"a"}},
        {"PERSON"},
        "challenge",
    )[0]
    assert a["value_gap"] == a["context_gap"] == 1 and a["unseen_n"] == 1


@pytest.mark.skipif(
    not (CHALLENGE / "review_sheet.csv").is_file(),
    reason="Challenge review inputs are intentionally not public deliverables",
)
def test_blind_review(tmp_path):
    with (CHALLENGE / "review_sheet.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 500
    assert all(
        not any(r[k] for k in ("reviewer_A", "reviewer_B", "adjudicated")) for r in rows
    )
    assert len({r["text"] for r in rows}) == 500
    assert all(not validate(r) for r in load("challenge"))
    sheet = tmp_path / "example.csv"
    with sheet.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        answer = json.dumps([dict(label="PERSON", start=0, end=2)])
        w.writerow(dict(rows[0], reviewer_A=answer, reviewer_B=answer))
    assert agreement(sheet)["f1"] == 1


@pytest.mark.skipif(
    not (ROOT / "resources/v2/challenge_originals.txt").is_file(),
    reason="Challenge generation seed inputs are intentionally not public deliverables",
)
def test_challenge_reproducible(tmp_path, monkeypatch):
    from src.v2 import challenge

    monkeypatch.setattr(challenge, "CHALLENGE", tmp_path)
    challenge.challenge()
    for name in [
        "challenge_dev.jsonl",
        "challenge_dev.meta.jsonl",
        "review_sheet.csv",
        "challenge_statistics.json",
    ]:
        assert (tmp_path / name).read_bytes() == (CHALLENGE / name).read_bytes()
    with pytest.raises(FileExistsError):
        challenge.challenge()
