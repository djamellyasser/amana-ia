"""Replay the archived worker, including its semantic gate and intra-model fusion."""

import json
from collections import Counter
from pathlib import Path

import pandas as pd

from src.data.loader import LABELS
from src.detection.entity_fusion import Fusion
from src.evaluation.metrics import match, metrics
from src.phase3.data import subset

R = Path("results/phase4")
K = Path("results/phase3b/446269bb8794280d")
SEM = set("PERSON LOCATION ADDRESS PROFESSION".split())
FIN = set("SALARY BALANCE TRANSACTION_AMOUNT LOAN_AMOUNT".split())
STRUCT = set(LABELS) - SEM - FIN


def choice():
    return json.load(open(K / "checkpoints/E6B.json"))["choice"]["threshold"]


def cached(n, s, rows, raw=False):
    path = K / "predictions" / f"{n}_{s}{'_raw' if raw else ''}.jsonl"
    out = []
    for r, p in zip(rows, map(json.loads, open(path)), strict=True):
        assert r["id"] == p["id"]
        out.append([dict(e, text=r["text"][e["start"] : e["end"]]) for e in p["spans"]])
    return out


def key(e):
    return e["start"], e["end"], e["label"]


def audit():
    flow = []
    history = []
    floors = {}
    threshold = choice()
    for s in ["calibration", "reporting", "challenge"]:
        rows = subset(s)
        raw = cached("E6B", s, rows, True)
        floors[s] = min(e["confidence"] for p in raw for e in p)
        if s == "calibration":
            continue
        hist = pd.read_csv(K / "results/overall_metrics.csv")
        for n in hist.experiment.unique():
            p = cached(n, s, rows)
            counts = [
                sum(x.total() for x in group)
                for group in zip(*(match(r["entities"], a) for r, a in zip(rows, p)))
            ]
            ref = hist.query("dataset==@s and experiment==@n and scope=='all'").iloc[0]
            assert list(ref[["tp", "fp", "fn"]]) == counts
            history.append(dict(dataset=s, experiment=n, **metrics(*counts)))
        data = {
            n: cached(n, s, rows)
            for n in ["E2", "E3b", "C", "E6B", "E8", "E10", "E10a"]
        }
        for n in ["E8", "E10", "E10a"]:
            parts = json.load(open(K / f"checkpoints/{n}.json"))["info"]["components"]
            c = Counter()
            for i, r in enumerate(rows):
                t = r["text"]
                g = set(map(key, r["entities"]))
                base = [e for part in parts[:-1] for e in data[part][i]]
                neural = Fusion(thresholds={"gliner": threshold}).merge(t, raw[i])
                assert neural == data["E6B"][i]
                f = Fusion()
                final = f.merge(t, base + [e for e in neural if e["label"] in SEM])
                assert final == data[n][i]
                full = Fusion().merge(t, base + neural)
                for stage, items in [
                    ("mapped", raw[i]),
                    ("accepted", [e for e in raw[i] if e["confidence"] >= threshold]),
                    ("E6B", neural),
                    ("input", [e for e in neural if e["label"] in SEM]),
                    ("retained", [e for e in final if e["source"] == "gliner"]),
                    ("original", final),
                    ("open", full),
                ]:
                    for e in items:
                        l = e["label"]
                        c[l, stage] += 1
                        c[l, stage + "TP"] += key(e) in g
                for (why, _, _, src, l), v in f.conflicts.items():
                    if src == "gliner":
                        c[l, why] += v
            for l in LABELS:
                a = lambda k: c[l, k]
                flow.append(
                    dict(
                        dataset=s,
                        experiment=n,
                        label=l,
                        raw_pre_mapping=None,
                        mapped=a("mapped"),
                        threshold_accepted=a("accepted"),
                        internal_drops=a("accepted") - a("E6B"),
                        E6B=a("E6B"),
                        fusion_input=a("input"),
                        source_policy=a("E6B") - a("input"),
                        duplicate=a("duplicate"),
                        conflict=a("type"),
                        overlap=a("overlap"),
                        retained=a("retained"),
                        correct=a("retainedTP"),
                        incorrect=a("retained") - a("retainedTP"),
                        delta_tp=a("openTP") - a("originalTP"),
                        delta_fp=a("open")
                        - a("original")
                        - a("openTP")
                        + a("originalTP"),
                    )
                )
    pd.DataFrame(flow).to_csv(R / "candidate_flow.csv", index=False)
    pd.DataFrame(history).to_csv(R / "historical_check.csv", index=False)
    print(floors)
    (R / "floors.json").write_text(json.dumps(floors))


if __name__ == "__main__":
    audit()
