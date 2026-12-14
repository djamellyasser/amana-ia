"""Frozen development diagnostics. No fitting or policy selection."""

import re
import resource
import time
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

from src.detection.gliner_detector import filter_candidates
from src.evaluation.metrics import match
from src.phase3.data import subset, vocabulary

from .adaptive_hybrid_detector import AdaptiveHybridDetector
from .candidate_audit import FIN, LABELS, SEM, STRUCT, K, R, cached, choice
from .conflict_resolution import overlap
from .full_label_fusion import fuse
from .structured.identifier_detector import detect
from .threshold_calibration import labels, rates, score

tables = defaultdict(list)


def add(table, **row):
    tables[table].append(row)


def summarize(stats, group):
    counts = np.array([stats[l] for l in sorted(group)])
    f = [rates(*c)["f1"] for c in counts]
    f = [x for x in f if x is not None]
    return dict(
        **rates(*counts.sum(axis=0)),
        macro_f1=np.mean(f) if f else None,
        macro_classes=len(f),
    )


def taxonomy(t, e, g):
    l = e["label"]
    v = t[e["start"] : e["end"]]
    if any(overlap(e, x) and x["label"] != l for x in g):
        return "cross-type overlap"
    if any(overlap(e, x) for x in g):
        return "Arabic boundary" if re.search("[ء-ي]", v) else "boundary"
    if l in FIN:
        return "financial"
    if l in STRUCT:
        return {"DATE_OF_BIRTH": "generic date", "AGE": "duration candidate"}.get(
            l, "numeric/reference or contact"
        )
    if re.search(r"bonjour|salut|salam|merci|مرحبا|سلام|صحا", v, re.I):
        return "greeting"
    if l == "LOCATION" and re.search(r"banque|poste|agence|بنك|بريد", v, re.I):
        return "organization cue"
    if l == "PERSON":
        if len(v.split()) > 1:
            return "multi-token PERSON"
        if v.istitle():
            return "capitalized singleton"
        return "other singleton"
    return "other semantic"


def evaluate(s, rows, n, preds, vocab):
    tag = dict(dataset=s, experiment=n)
    groups = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    errors = Counter()
    seen = Counter()
    docs = []
    for r, p in zip(rows, preds, strict=True):
        t = r["text"]
        g = r["entities"]
        lang = r["language"]
        assert all(t[e["start"] : e["end"]] == e["text"] for e in p)
        assert all(a["end"] <= b["start"] for a, b in zip(p, p[1:]))
        tp, fp, fn = match(g, p)
        doc = [x.total() for x in (tp, fp, fn)]
        docs.append(doc)
        add("per_document_metrics", **tag, id=r["id"], **rates(*doc))
        for j, h in enumerate((tp, fp, fn)):
            for (a, b, l), count in h.items():
                for k in ("all", lang):
                    groups[k][l][j] += count
                if j == 1:
                    errors[
                        lang, l, "FP", taxonomy(t, dict(start=a, end=b, label=l), g)
                    ] += count
                else:
                    flag = "seen" if t[a:b] in vocab[l] else "unseen"
                    seen[l, flag] += count
                    if j == 0:
                        seen[l, flag + "TP"] += count
                    else:
                        ov = [e for e in p if e["start"] < b and e["end"] > a]
                        reason = (
                            "uncovered"
                            if not ov
                            else "wrong type"
                            if any(e["start"] == a and e["end"] == b for e in ov)
                            else "partial"
                        )
                        errors[lang, l, "FN", reason] += count
    for (lang, l, kind, why), count in errors.items():
        add(
            "error_analysis",
            **tag,
            language=lang,
            label=l,
            kind=kind,
            reason=why,
            count=count,
        )
    stats = groups.pop("all")
    for lang, st in groups.items():
        add("per_language_metrics", **tag, language=lang, **summarize(st, LABELS))
    for l in LABELS:
        add("per_entity_metrics", **tag, label=l, **rates(*stats[l]))
        for f in ("seen", "unseen"):
            a = seen[l, f + "TP"]
            b = seen[l, f]
            add(
                "generalization_metrics",
                **tag,
                label=l,
                stratum=f,
                tp=a,
                gold=b,
                recall=a / b if b else None,
            )
    supported = labels if n == "E6B" else STRUCT - {"EMAIL"} if n == "E14F" else LABELS
    for scope, ls in [
        ("all", LABELS),
        ("supported", supported),
        ("common", labels),
        ("financial", FIN),
        ("structured", STRUCT),
        ("semantic", SEM),
    ]:
        summary = summarize(stats, ls)
        if scope == "all":
            d = score(rows, preds)
            assert (
                d["tp"] == summary["tp"]
                and d["fp"] == summary["fp"]
                and d["fn"] == summary["fn"]
            )
            summary.update(d)
            summary.update(
                {
                    k: sum(v for (*_, why), v in errors.items() if why == k)
                    for k in ["uncovered", "partial", "wrong type"]
                }
            )
        add("overall_metrics", **tag, scope=scope, **summary)
    return np.array(docs)


def bootstrap(s, docs):
    rng = np.random.default_rng(42)
    for x, y in [("E10a", "E15"), ("E10a", "E11a"), ("E11", "E12"), ("E12", "E15")]:
        vals = []
        for _ in range(1000):
            ix = rng.integers(len(docs[x]), size=len(docs[x]))
            a, b = [rates(*docs[n][ix].sum(axis=0)) for n in (x, y)]
            vals.append([b[m] - a[m] for m in ["f1", "recall"]])
        for i, k in enumerate(["f1", "recall"]):
            lo, hi = np.quantile(np.array(vals)[:, i], [0.025, 0.975])
            add("bootstrap", dataset=s, baseline=x, system=y, metric=k, low=lo, high=hi)


def run():
    threshold = choice()
    d = AdaptiveHybridDetector()
    vocab = vocabulary()
    cfg = d.cfg
    for s in ["reporting", "challenge"]:
        rows = subset(s)
        raw = cached("E6B", s, rows, True)
        docs = {}
        start = time.perf_counter()
        parts = [d.components(r["text"], p) for r, p in zip(rows, raw)]
        shared = (time.perf_counter() - start) * 1000 / len(rows)

        def run_one(n, fn, shared_ms=shared):
            hits = []
            rejs = Counter()
            ms = []
            reviews = 0
            for r, p in zip(rows, parts):
                start = time.perf_counter()
                d.rejections = Counter()
                d.review_queue = []
                hits.append(fn(r["text"], p))
                ms.append(1000 * (time.perf_counter() - start))
                rejs.update(d.rejections)
                reviews += len(d.review_queue)
            for why, count in rejs.items():
                add("rejections", dataset=s, experiment=n, reason=why, count=count)
            add(
                "runtime_metrics",
                dataset=s,
                experiment=n,
                shared_feature_ms=shared_ms,
                mean_ms=np.mean(ms),
                p95_ms=np.percentile(ms, 95),
                process_peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                / 1024,
                review_items=reviews,
            )
            docs[n] = evaluate(s, rows, n, hits, vocab)
            print(s, n, tables["overall_metrics"][-6]["f1"], flush=True)

        for n in ["E2", "E4+C", "E6B", "E8", "E10a"]:
            docs[n] = evaluate(s, rows, n, cached(n, s, rows), vocab)

        def merge(t, p):
            rejected = []
            b, neural = p[:2]
            if n.startswith("E11"):
                neural = filter_candidates(t, neural, threshold)
            out = fuse(t, b + neural, pol, th, rejected)
            d.rejections = Counter(r for e, r in rejected)
            return out

        for n in ["E11a", "E11", "E12a", "E12", "E12c", "E12d"]:
            pol = "a" if n == "E11a" else cfg["policy"]
            th = (
                None
                if n.startswith("E11")
                else cfg["thresholds"][(cfg["winner"] if n == "E12" else n)[-1]]
            )
            run_one(n, merge)
        run_one("E14F", lambda t, p: fuse(t, detect(t)), 0)
        for n in ["E15a", "E15b", "E15c", "E15"]:
            run_one(n, lambda t, p: d.combine(t, p, d.variant if n == "E15" else n))
        for drop in [
            "neural_fin",
            "dictionary_normalized",
            "cue",
            "financial",
            "structured",
            "gliner",
        ]:
            run_one("without_" + drop, lambda t, p: d.combine(t, p, d.variant, drop))
        run_one("E15_global", lambda t, p: d.combine(t, p, "guard_global"))
        run_one("E15_replay", lambda t, p: d.detect_from_candidates(t, p[1]), 0)
        assert np.array_equal(docs["E15"], docs["E15_replay"])
        bootstrap(s, docs)
    for k, records in tables.items():
        df = pd.DataFrame(records)
        if k == "runtime_metrics":
            old = pd.read_csv(K / "results/runtime_metrics.csv")
            df = pd.concat(
                [df, old[old.experiment.isin(["E2", "E4+C", "E6B", "E8", "E10a"])]]
            )
        df.to_csv(R / (k + ".csv"), index=False)
    overall = pd.DataFrame(tables["overall_metrics"])
    for k, scope in [
        ("financial_metrics", "financial"),
        ("structured_metrics", "structured"),
        ("ablation_results", "all"),
    ]:
        overall[overall.scope == scope].dropna(axis=1, how="all").to_csv(
            R / (k + ".csv"), index=False
        )


if __name__ == "__main__":
    run()
