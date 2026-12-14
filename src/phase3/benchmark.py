"""Each worker runs a single system on CPU, followed by scoring in the same process."""

import json
import pickle
import random
import resource
import sys
import time
from collections import Counter, defaultdict

import numpy as np
import pandas as pd
import psutil
import regex

from src.data.loader import LABELS
from src.detection.base import Legacy
from src.detection.dictionary_detector import DictionaryDetector
from src.detection.hybrid_ai_detector import HybridAI
from src.detection.hybrid_dictionary_detector import HybridDictionaryDetector
from src.detection.regex_detector import RegexDetector
from src.evaluation.metrics import evaluate, match
from src.v2.benchmark import Capture, stratify
from src.v2.common import load

from .cues import CueDetector
from .data import OUT, contexts, subset, vocabulary


def model(name):
    def dictionary(normalized=True):
        return DictionaryDetector(load("V2", "train"), normalized)

    if name in ("E1", "E2"):
        return Legacy(RegexDetector(mode=name))
    if name in ("E3a", "E3b"):
        return Legacy(dictionary(name == "E3b"))
    if name == "E4":
        return Legacy(HybridDictionaryDetector(dictionary()))
    if name == "C":
        return CueDetector(load("V2", "train"))
    if name in ("E2+C", "E4+C"):
        return HybridAI(model(name[:-2]), model("C"))
    from .optional import configure, system

    if name not in ("E5a", "E5b"):
        configure()
    return system(name, model)


def milliseconds(fn):
    start = time.perf_counter()
    fn()
    return (time.perf_counter() - start) * 1000


def diagnostic(rows, predictions, values, labels):
    flags = Counter()
    matrix = []
    for r, p in zip(rows, predictions, strict=True):
        hits, extra, missed = match(r["entities"], p)
        unseen = lost = 0
        for e in r["entities"]:
            a, b, l, v = e["start"], e["end"], e["label"], e["text"]
            fresh = v not in values[l]
            error = (a, b, l) in missed
            if l == "PERSON" and fresh:
                unseen += 1
                lost += error
            groups = [r["language"]]
            if l == "PERSON":
                if fresh:
                    groups.append("unseen name")
                if regex.search(r"\p{Arabic}", v):
                    groups.append("Arabic-script name")
                if len(v.split()) > 2 or "-" in v:
                    groups.append("compound proxy")
                if regex.search(r"\p{Latin}", v):
                    groups.append("Latin name / transliteration review")
            if l in (
                "RIB",
                "RIP",
                "SALARY",
                "LOAN_AMOUNT",
                "TRANSACTION_AMOUNT",
                "BALANCE",
            ):
                groups.append("financial context review")
            for g in groups:
                flags[g, "gold"] += 1
                flags[g, "missed"] += error
        matrix.append(
            [
                hits.total(),
                extra.total(),
                missed.total(),
                unseen,
                lost,
                int(bool(missed)),
                int(bool(r["entities"])),
            ]
        )
    x = np.array(matrix, dtype=float)
    rng = np.random.default_rng(42)
    draws = np.array(
        [x[rng.integers(len(x), size=len(x))].sum(0) for _ in range(1000)]
    ).T
    t, f, n, u, l, m, d = draws
    ci = []
    for k, num, den in [
        ("micro_f1", 2 * t, 2 * t + f + n),
        ("recall", t, t + n),
        ("unseen_person_recall", u - l, u),
        ("missed_rate", m, d),
    ]:
        ok = den > 0
        if ok.any():
            lo, hi = np.quantile(num[ok] / den[ok], [0.025, 0.975])
            ci.append(dict(metric=k, lower=lo, upper=hi, draws=int(ok.sum())))
    return ci, [
        dict(flag=g, gold=flags[g, "gold"], missed=flags[g, "missed"])
        for g in sorted({g for g, _ in flags})
    ]


def score(name):
    random.seed(42)
    np.random.seed(42)
    rows = subset("reporting")
    pilot = subset("calibration")
    sample = [
        next(r["text"] for r in pilot if r["language"] == l)
        for l in ["ar", "dz", "fr", "mixed", "arabizi"]
    ]
    process = psutil.Process()
    start = process.memory_info().rss
    t = time.perf_counter()
    det = model(name)
    load_time = (time.perf_counter() - t) * 1000
    first = milliseconds(lambda: det.detect(sample[0]))
    warm = milliseconds(lambda: det.detect_batch(sample)) / len(sample)
    delta = process.memory_info().rss - start
    info = getattr(det, "info", {})
    if hasattr(det, "components"):
        info = [getattr(x, "info", {}) for x in det.components]
    tables = defaultdict(list)
    cache = []
    common = (
        ["PERSON", "LOCATION"]
        if {"PERSON", "LOCATION"} <= det.supported
        else ["PHONE", "EMAIL"]
    )
    for cohort in ("reporting", "challenge"):
        if cohort == "challenge":
            rows = subset("challenge")
        if hasattr(det, "fusion"):
            det.fusion.conflicts.clear()
        capture = Capture(det)
        result = evaluate(capture, rows, name, det.supported, common)
        if hasattr(det, "fusion"):
            for (
                reason,
                source,
                label,
                other,
                other_label,
            ), count in det.fusion.conflicts.items():
                result["conflicts"].append(
                    dict(
                        reason=reason,
                        kept=source,
                        label=label,
                        rejected=other,
                        rejected_label=other_label,
                        count=count,
                    )
                )
        lat = result["latency_metrics"][0]
        texts = [r["text"] for r in rows[:128]]

        def batches():
            for i in range(0, len(texts), 4):
                det.detect_batch(texts[i : i + 4])

        batch_time = milliseconds(batches)
        lat.update(
            load_ms=load_time,
            first_ms=first,
            warm_mean_ms=warm,
            device="cpu",
            batch_size=1,
            batch_probe_n=len(texts),
            api_batch_size=4,
            batch_docs_per_second=1000 * len(texts) / batch_time,
            peak_process_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            loaded_rss_delta_mib=delta / 2**20,
            peak_vram_mib=None,
            serialized_detector_bytes=len(pickle.dumps(det))
            if name.startswith(("E1", "E2", "E3", "E4", "C")) and name != "E10"
            else None,
        )
        for record in result["overall_metrics"]:
            labels = {"all": LABELS, "supported": det.supported, "common": common}[
                record["scope"]
            ]
            n = sum(any(e["label"] in labels for e in r["entities"]) for r in rows)
            record.update(
                positive_docs=n,
                missed_rate=record["documents_with_fn"] / n if n else None,
                labels=" ".join(sorted(labels)),
            )
        for key in ["overall_metrics", "per_language_metrics", "per_document_metrics"]:
            for rec in result[key]:
                if rec["scope"] == "common":
                    rec["scope"] = "+".join(common)
        cache.append((cohort, rows, capture.outputs, result))
    values = vocabulary()
    for cohort, rows, predictions, result in cache:
        result["generalization_metrics"] = stratify(
            rows, predictions, contexts(rows), values, det.supported, "phase3"
        )
        result["intervals"], result["review"] = diagnostic(
            rows, predictions, values, det.supported
        )
        for key, records in result.items():
            tables[key].extend(
                [dict(x, dataset=cohort, experiment=name) for x in records]
            )
    path = OUT / "runtime" / name
    path.mkdir(exist_ok=True)
    (path / "info.json").write_text(
        json.dumps(info, indent=2, ensure_ascii=False), encoding="utf8"
    )
    for key, data in tables.items():
        if data:
            pd.DataFrame(data).to_csv(path / f"{key}.csv", index=False)
    print(name, "scored", flush=True)


def combine(names):
    for file in sorted(
        {p.name for n in names for p in (OUT / "runtime" / n).glob("*.csv")}
    ):
        frames = [
            pd.read_csv(OUT / "runtime" / n / file)
            for n in names
            if (OUT / "runtime" / n / file).exists()
        ]
        pd.concat(frames, ignore_index=True).to_csv(
            OUT / "comparison" / file, index=False
        )
    comparison = OUT / "comparison"
    f = pd.read_csv(comparison / "overall_metrics.csv")
    f = f[f.scope == "all"].copy()
    f["ablation"] = f.experiment.map(
        {
            "E1": "A",
            "E2": "B",
            "E3b": "C",
            "E4": "E",
            "E10": "G",
            "E6": "D",
            "E7": "D",
            "E7d": "D",
            "E8": "F",
            "E9": "F",
            "E9d": "F",
            "C": "CPU only",
            "E2+C": "CPU + rules",
            "E4+C": "CPU + rules + lookup",
        }
    )
    f.to_csv(comparison / "ablation_results.csv", index=False)


if __name__ == "__main__":
    score(sys.argv[1])
