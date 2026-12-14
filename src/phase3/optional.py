"""Optional checkpoint acquisition is a distinct operation with no dataset reads."""

import json
import os
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.loader import ROOT
from src.detection.gliner_detector import GLiNERDetector, filter_candidates
from src.detection.hybrid_ai_detector import HybridAI
from src.detection.presidio_detector import PresidioDetector
from src.detection.xlmr_detector import XLMRDetector
from src.evaluation.metrics import match, metrics

from .data import OUT, subset, vocabulary

CFG = json.loads((ROOT / "configs/phase3.json").read_text("utf8"))
LOCK = OUT / "runtime/revisions.json"


def acquire(keys):
    from huggingface_hub import HfApi, snapshot_download

    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {}
    for key in keys:
        repo = CFG["checkpoints"][key]
        revision = (
            lock[key]["revision"] if key in lock else HfApi().model_info(repo).sha
        )
        path = snapshot_download(
            repo_id=repo,
            revision=revision,
            allow_patterns=["*.json", "*.model", "*.txt", "*.safetensors"]
            if key != "backbone"
            else ["*.json", "*.model", "*.txt"],
        )
        if key != "backbone" and not (Path(path) / "model.safetensors").exists():
            raise FileNotFoundError("No safetensors checkpoint")
        lock[key] = dict(
            repo=repo,
            revision=revision,
            bytes=sum(f.stat().st_size for f in Path(path).rglob("*") if f.is_file()),
        )
        LOCK.write_text(json.dumps(lock, indent=2), encoding="utf8")


def checkpoint(key):
    if not LOCK.exists():
        raise FileNotFoundError(
            "No local checkpoint lock. Run acquisition in a network-enabled environment."
        )
    from huggingface_hub import snapshot_download

    spec = json.loads(LOCK.read_text())[key]
    if spec["repo"] != CFG["checkpoints"][key]:
        raise ValueError("Model mismatch")
    return snapshot_download(
        spec["repo"], revision=spec["revision"], local_files_only=True
    )


def calibrate(rows, predictions, training_values, name, threshold, prompt):
    ids = {r["id"] for r in rows}
    allowed = set((OUT / "partitions/calibration.txt").read_text().splitlines())
    if ids != allowed or len(ids) != len(rows):
        raise ValueError("Calibration IDs only")
    tp = fp = fn = neg = flag = unseen = found = 0
    for row, p in zip(rows, predictions, strict=True):
        g = row["entities"]
        hits, x, m = match(g, p)
        tp += hits.total()
        fp += x.total()
        fn += m.total()
        neg += not g
        flag += not g and bool(p)
        for e in g:
            if e["label"] == "PERSON" and e["text"] not in training_values:
                unseen += 1
                found += int((e["start"], e["end"], "PERSON") in hits)
    return dict(
        experiment=name,
        threshold=threshold,
        prompt=prompt,
        **metrics(tp, fp, fn),
        unseen_found=found,
        unseen_n=unseen,
        unseen_recall=found / unseen,
        negative_n=neg,
        negative_fp=flag,
        fpr=flag / neg,
    )


def select(records):
    # Prespecified score. Accuracy on unseen names outweighs full-schema precision.
    return max(
        records,
        key=lambda r: (
            0.5 * r["unseen_recall"]
            + 0.3 * r["recall"]
            + 0.2 * (r["precision"] or 0)
            - 0.25 * r["fpr"],
            r["f1"],
        ),
    )


def calibrate_backend(name):
    rows = subset("calibration")
    people = vocabulary()["PERSON"]
    results = []
    if name == "E6":
        d = GLiNERDetector(checkpoint("gliner"), CFG["prompts"]["semantic"])
        for prompt, labels in CFG["prompts"].items():
            d.configure(labels, 0.2)
            cache = [d.candidates(r["text"]) for r in rows]
            for t in CFG["thresholds"]:
                pred = [
                    filter_candidates(r["text"], h, t)
                    for r, h in zip(rows, cache, strict=True)
                ]
                results.append(calibrate(rows, pred, people, name, t, prompt))
    else:
        d = system(name, None)
        results.append(
            calibrate(
                rows, [d.detect(r["text"]) for r in rows], people, name, None, None
            )
        )
    folder = OUT / ("gliner" if name == "E6" else "xlmr")
    pd.DataFrame(results).to_csv(folder / f"{name}_calibration.csv", index=False)
    (folder / f"{name}_choice.json").write_text(
        json.dumps(select(results), indent=2), encoding="utf8"
    )


def restricted(d):
    from src.detection.base import BaseDetector

    class Semantic(BaseDetector):
        supported = d.supported & {"PERSON", "LOCATION", "ADDRESS", "PROFESSION"}
        info = d.info

        def detect(self, text):
            return [p for p in d.detect(text) if p["label"] in self.supported]

    return Semantic()


def system(name, factory):
    if name in ("E5a", "E5b"):
        return PresidioDetector("en" if name == "E5a" else "fr")
    if name == "E6":
        choice = json.loads((OUT / "gliner/E6_choice.json").read_text())
        return GLiNERDetector(
            checkpoint("gliner"), CFG["prompts"][choice["prompt"]], choice["threshold"]
        )
    if name in ("E7", "E7d"):
        key = "xlmr" if name == "E7" else "distil"
        return XLMRDetector(checkpoint(key), key)
    if name in ("E8", "E9", "E9d"):
        neural = {"E8": "E6", "E9": "E7", "E9d": "E7d"}[name]
        return HybridAI(factory("E2"), restricted(factory(neural)))
    if name == "E10":
        winner = json.loads((OUT / "hybrid/selection.json").read_text())["experiment"]
        return HybridAI(factory("E2"), factory("E3b"), restricted(factory(winner)))
    raise ValueError(name)


def configure():
    os.environ.update(
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        HF_HUB_DISABLE_TELEMETRY="1",
        CUDA_VISIBLE_DEVICES="",
    )
    random.seed(42)
    np.random.seed(42)
    import torch

    torch.manual_seed(42)
    torch.set_num_threads(min(4, os.cpu_count() or 1))


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        acquire(sys.argv[2:])
    else:
        configure()
        calibrate_backend(sys.argv[1])
