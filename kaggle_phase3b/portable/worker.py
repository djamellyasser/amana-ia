"""One isolated model per process. Selection uses original calibration IDs only."""

import gc
import json
import os
import platform
import random
import resource
import sys
import time
from collections import defaultdict
from importlib import metadata
from pathlib import Path

import numpy as np
from backends import SpanNER, TokenNER, acquire, snapshots
from diagnostics import SEM, analyze
from src.detection.base import check
from src.detection.entity_fusion import Fusion
from src.detection.gliner_detector import filter_candidates
from src.detection.presidio_detector import PresidioDetector
from src.phase3.benchmark import model
from src.phase3.data import subset, vocabulary
from src.phase3.optional import calibrate, select
from store import (
    OUT,
    ROOT,
    SOURCE,
    enc,
    fingerprint,
    finish,
    get,
    js,
    record,
    require,
    status,
    valid,
    write,
)

CFG = get(ROOT / "configs/kaggle.json")
NEURAL = {
    "E6A": "gliner",
    "E6B": "gliner",
    "E6M": "gliner",
    "E7": "xlmr",
    "E7d": "distil",
}
PROMPTS = {"E6A": "semantic", "E6B": "expanded", "E6M": "multilingual"}
BASE = ["E2", "E3b", "E4", "C", "E2+C", "E4+C"]
PRES = ["E5a", "E5b"]
HYBRIDS = ["E8", "E9", "E10", "E10a", "E10b"]
ALL = BASE + PRES + list(NEURAL) + HYBRIDS


def payload(n):
    return get(OUT / "checkpoints" / f"{n}.json")


def deps(name):
    if name not in HYBRIDS:
        return []
    candidates = [
        n
        for n in NEURAL
        if valid(n)
        and (
            name == "E10"
            or (name in ("E8", "E10a") and n in PROMPTS)
            or (name in ("E9", "E10b") and n == "E7")
        )
    ]
    if not candidates:
        return None
    winner = select([payload(n)["choice"] for n in candidates])["experiment"]
    return (
        ["E2"]
        + (["E3b"] if name.startswith("E10") else [])
        + (["C"] if name in ["E10a", "E10b"] else [])
        + [winner]
    )


def offset_only(preds):
    return [
        {k: p[k] for k in ["label", "start", "end", "source", "confidence"]}
        for p in preds
    ]


def recover(source, rows, cohort):
    path = OUT / "predictions" / f"{source}_{cohort}.jsonl"
    result = []
    with path.open(encoding="utf8") as stream:
        for line, r in zip(stream, rows, strict=True):
            entry = json.loads(line)
            require(entry["id"] == r["id"], "Misaligned prediction IDs")
            ps = [
                dict(p, text=r["text"][p["start"] : p["end"]]) for p in entry["spans"]
            ]
            result.append(check(r["text"], ps))
    return result


def version(package):
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return None


def config(name, parts):
    key = NEURAL.get(name)
    packages = ["numpy", "pandas", "regex"]
    spec = {}
    if key:
        packages += [
            "torch",
            "transformers",
            "tokenizers",
            "sentencepiece",
            "huggingface_hub",
            "safetensors",
            "accelerate",
        ]
        if key == "gliner":
            packages += ["gliner"]
        roles = [key] + (["backbone"] if key == "gliner" else [])
        try:
            spec = snapshots({k: CFG["checkpoints"][k] for k in roles})
        except Exception:
            if not valid(name):
                raise
            # No live revision check available. Only reuse the explicitly recorded SHA.
            spec = get(OUT / "configs" / f"{name}.json")["models"]
            require(
                set(spec) == set(roles)
                and all(
                    spec[k]["repo"] == CFG["checkpoints"][k]
                    and len(spec[k]["revision"]) == 40
                    for k in roles
                ),
                "Revision lock mismatch",
            )
            print(name, "Offline, using attached revision lock")
    if name in PRES:
        packages += [
            "presidio-analyzer",
            "spacy",
            "en_core_web_lg" if name == "E5a" else "fr_core_news_sm",
        ]
    hashes = {
        k: v["sha256"]
        for k, v in get(ROOT / "export_manifest.json")["files"].items()
        if k.endswith(".jsonl") or "/partitions/" in k
    }
    return dict(
        name=name,
        source=SOURCE,
        hashes=hashes,
        settings=CFG,
        models=spec,
        packages={k: version(k) for k in packages},
        python=platform.python_version(),
        components={p: record(p)["key"] for p in parts},
    )


def timed(fn, sync):
    sync()
    start = time.perf_counter()
    value = fn()
    sync()
    return value, (time.perf_counter() - start) * 1000


def batches(fn, texts, size, release):
    out = []
    while len(out) < len(texts):
        try:
            chunk = texts[len(out) : len(out) + size]
            preds = fn(chunk)
            require(len(preds) == len(chunk), "Batch mismatch")
            out.extend(preds)
            continue
        except RuntimeError as ex:
            if "out of memory" not in str(ex).lower() or size == 1:
                raise
        size = max(1, size // 2)
        release()
        print("GPU memory limit, retry at batch", size, flush=True)
    return out, size


def run(name):
    parts = deps(name)
    if parts is None or not all(valid(p) for p in parts):
        status(name, "skipped", reason="Missing completed components")
        return
    conf = config(name, parts)
    if valid(name, fingerprint(conf)):
        print(name, "verified cached result", flush=True)
        return
    status(name, "skipped", reason="Started, no committed checkpoint yet")
    random.seed(42)
    np.random.seed(42)
    neural = name in NEURAL
    span = name in PROMPTS
    device = "cpu"
    files = []
    sync = lambda: None
    size = 1

    def release():
        gc.collect()
        if device == "cuda":
            torch.cuda.empty_cache()

    if neural:
        import torch

        torch.manual_seed(42)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        if device == "cuda":
            sync = torch.cuda.synchronize
            torch.cuda.reset_peak_memory_stats()
            size = CFG["batch"]
        paths = acquire(conf["models"])
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
    chosen = None
    cal = subset("calibration")
    tables = defaultdict(list)
    info = {}
    fusion = Fusion()
    values = vocabulary()
    load_time = 0
    probe = []
    if not parts:

        def factory():
            if name in PRES:
                return PresidioDetector("en" if name == "E5a" else "fr")
            if span:
                return SpanNER(paths["gliner"], CFG["prompts"][PROMPTS[name]], device)
            if neural:
                return TokenNER(paths[NEURAL[name]], NEURAL[name], device)
            return model(name)

        detector, load_time = timed(factory, sync)
        fn = detector.batch if neural else detector.detect_batch
        labels = detector.supported
        info = getattr(detector, "info", {})
        examples = [
            next(r["text"] for r in cal if r["language"] == lang)
            for lang in ["ar", "fr", "mixed", "dz", "arabizi"]
        ]
        for text in examples:
            hits, duration = timed(lambda: fn([text])[0], sync)
            check(text, hits)
            probe.append(duration)
        print(name, "smoke passed on five calibration messages", device, flush=True)
    else:
        labels = set().union(
            *(
                set(payload(p)["labels"])
                if p not in NEURAL
                else set(payload(p)["labels"]) & SEM
                for p in parts
            )
        )
        info = {"components": parts}

    def save_predictions(cohort, rows, preds):
        path = OUT / "predictions" / f"{name}_{cohort}.jsonl"
        write(
            path,
            b"".join(
                enc(dict(id=r["id"], spans=offset_only(p))) + b"\n"
                for r, p in zip(rows, preds, strict=True)
            ),
        )
        files.append(path)

    for cohort in (["calibration"] if neural else []) + ["reporting", "challenge"]:
        rows = cal if cohort == "calibration" else subset(cohort)
        texts = [r["text"] for r in rows]
        timings = []
        predictions = []
        if parts:
            series = [recover(p, rows, cohort) for p in parts]
            fusion.conflicts.clear()
            for t, groups in zip(texts, zip(*series, strict=True), strict=True):

                def combine():
                    return fusion.merge(
                        t,
                        [
                            x
                            for p, group in zip(parts, groups)
                            for x in group
                            if p not in NEURAL or x["label"] in SEM
                        ],
                    )

                hit, ms = timed(combine, sync)
                timings.append(ms)
                predictions.append(hit)
            for (why, kept, label, dropped, other), count in fusion.conflicts.items():
                tables["conflicts"].append(
                    dict(
                        dataset=cohort,
                        reason=why,
                        kept=kept,
                        label=label,
                        dropped=dropped,
                        other=other,
                        count=count,
                    )
                )
        else:
            for i in range(0, len(texts), size):
                # Freeze step per pass. Inner retry handles the old chunk after downsizing.
                if i == 0:
                    step = size
                chunk = texts[i : i + step]
                (batch, size), ms = timed(
                    lambda: batches(fn, chunk, size, release), sync
                )
                timings.extend([ms / len(chunk)] * len(chunk))
                predictions.extend(batch)
                if i and i % 500 == 0:
                    print(name, cohort, i, flush=True)
        require(len(predictions) == len(rows), "Incomplete inference")
        if cohort == "calibration":
            save_predictions("calibration_raw", rows, predictions)
            for threshold in CFG["thresholds"] if span else [None]:
                trial = (
                    [
                        filter_candidates(t, h, threshold)
                        for t, h in zip(texts, predictions)
                    ]
                    if span
                    else predictions
                )
                tables["threshold_metrics"].append(
                    calibrate(
                        rows,
                        trial,
                        values["PERSON"],
                        name,
                        threshold,
                        PROMPTS.get(name),
                    )
                )
            chosen = select(tables["threshold_metrics"])
            continue
        if span:
            save_predictions(cohort + "_raw", rows, predictions)
            predictions = [
                filter_candidates(t, h, chosen["threshold"])
                for t, h in zip(texts, predictions)
            ]
        save_predictions(cohort, rows, predictions)
        for key, records in analyze(name, rows, predictions, labels, values).items():
            tables[key].extend(dict(x, dataset=cohort) for x in records)
        runtime = dict(
            dataset=cohort,
            documents=len(rows),
            device=device,
            batch=size,
            timing="fusion only" if parts else "batch amortized",
            load_ms=load_time if not parts else None,
            first_ms=probe[0] if probe else None,
            warm_ms=np.mean(probe[1:]) if probe else None,
            mean_ms=np.mean(timings),
            median_ms=np.median(timings),
            p95_ms=np.percentile(timings, 95),
            docs_per_second=1000 / np.mean(timings),
            peak_ram_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            peak_vram_mib=torch.cuda.max_memory_allocated() / 2**20
            if device == "cuda"
            else None,
        )
        if parts:
            previous = [
                next(
                    r
                    for r in payload(p)["tables"]["runtime_metrics"]
                    if r["dataset"] == cohort
                )
                for p in parts
            ]
            runtime["estimated_pipeline_ms"] = runtime["mean_ms"] + sum(
                r["mean_ms"] for r in previous
            )
        tables["runtime_metrics"].append(runtime)
    if span:
        info["unmapped_bank_account_candidates"] = detector.discarded
    result = dict(
        tables=tables,
        labels=sorted(labels),
        unsupported=sorted(set(CFG["schema"]) - labels),
        info=info,
        choice=chosen,
    )
    path = OUT / "checkpoints" / f"{name}.json"
    js(path, result)
    finish(name, conf, files + [path])


def main(name):
    require(name in ALL, "Unknown experiment")
    try:
        if name in NEURAL:
            import torch

            with torch.inference_mode():
                run(name)
        else:
            run(name)
    except Exception as e:
        import re
        import traceback

        last = traceback.extract_tb(e.__traceback__)[-1]
        reason = (
            type(e).__name__
            + " in "
            + Path(last.filename).name
            + " line "
            + str(last.lineno)
        )
        if (
            isinstance(e, (ImportError, FileNotFoundError))
            or "out of memory" in str(e).lower()
        ):
            reason += " " + re.sub("hf_[a-zA-Z0-9]+", "[redacted]", str(e)[:180])
        status(name, "failed", reason=reason)
    finally:
        gc.collect()
        if "torch" in sys.modules and sys.modules["torch"].cuda.is_available():
            sys.modules["torch"].cuda.empty_cache()


if __name__ == "__main__":
    main(sys.argv[1])
