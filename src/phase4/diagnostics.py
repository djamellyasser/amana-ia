"""Offline checks, with no logging of text values."""

import json
import re
from collections import Counter

import pandas as pd

from src.detection.entity_fusion import Fusion
from src.detection.gliner_detector import filter_candidates
from src.v2.common import load

from .adaptive_hybrid_detector import AdaptiveHybridDetector
from .candidate_audit import SEM, R, cached, choice, key, subset
from .financial.amount_detector import detect
from .financial.context_extractor import context
from .financial.role_classifier import rule
from .threshold_calibration import inputs


def main():
    d = AdaptiveHybridDetector()
    neutral = Counter(
        w
        for r in load("V2", "train")
        if not r["entities"]
        for w in re.findall(r"\w+", r["text"].casefold())
    )
    out = []
    cutoff = choice()
    for s in ["calibration", "reporting", "challenge"]:
        rows = subset(s)
        if s == "calibration":
            preds = [
                Fusion().merge(
                    r["text"],
                    b
                    + [
                        e
                        for e in filter_candidates(r["text"], n, cutoff)
                        if e["label"] in SEM
                    ],
                )
                for r, (b, n) in zip(rows, inputs(rows))
            ]
        else:
            preds = cached("E10a", s, rows)
        counts = Counter()
        for r, p in zip(rows, preds):
            g = set(map(key, r["entities"]))
            for e in p:
                if key(e) in g:
                    continue
                v = e["text"]
                l = e["label"]
                counts["all_fp"] += 1
                if l == "PERSON":
                    counts["person_fp"] += 1
                    counts["person_common_in_negative_train"] += (
                        neutral[v.casefold()] >= 10
                    )
                    counts["person_multiword"] += len(v.split()) > 1
                    counts["person_greeting"] += bool(
                        re.search("bonjour|salut|merci|مرحبا|سلام|صحا", v, re.I)
                    )
                    counts["person_fr_titlecase"] += (
                        r["language"] == "fr" and v.istitle()
                    )
                    counts["person_arabizi"] += r["language"] == "arabizi"
                if l == "LOCATION":
                    counts["location_org_cue"] += bool(
                        re.search("banque|poste|agence|بنك|بريد", v, re.I)
                    )
        out.append(dict(dataset=s, **counts))
    pd.DataFrame(out).to_csv(R / "fp_probes.csv", index=False)
    probes = [
        "Le prix public est de 300 DA.",
        "La livraison coûte 250 DA.",
        "تذكرة ب 200 دج",
        "Tarif affiché 1500 DZD",
        "Kitab b 900 DA",
        "سعر القهوة 100 دينار",
    ]
    x = [context(t, detect(t), 0, 20) for t in probes]
    results = {
        k: dict(n=len(x), other=sum(y == "OTHER" for y in pred))
        for k, pred in [("rules", map(rule, x)), ("logistic", d.classifier.predict(x))]
    }
    (R / "supplemental.json").write_text(json.dumps(results, default=int))


if __name__ == "__main__":
    main()
