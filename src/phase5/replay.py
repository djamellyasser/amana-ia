"""Read-only, ID and digest checked, fictional development fixtures."""

import json
from hashlib import sha256
from pathlib import Path

from src.phase4.adaptive_hybrid_detector import AdaptiveHybridDetector
from src.phase4.candidate_audit import K, cached, subset


def detector():
    d = AdaptiveHybridDetector()
    if d.variant != "guard_recall":
        raise ValueError("Wrong E15 configuration")
    return d


def fixtures(cohort):
    if cohort not in ("challenge", "calibration"):
        raise ValueError("Development only")
    files = json.loads((K / "experiment_manifest.json").read_text())["files"]
    source = json.loads((K / "configs/export_manifest.json").read_text())["files"]
    path = (
        "challenge_v2/challenge_dev.jsonl"
        if cohort == "challenge"
        else "data_v2/dev.jsonl"
    )
    cache = f"predictions/E6B_{cohort}_raw.jsonl"
    for f, h in [(Path(path), source[path]["sha256"]), (K / cache, files[cache])]:
        if sha256(f.read_bytes()).hexdigest() != h:
            raise ValueError("Incompatible corpus or cache")
    rows = subset(cohort)
    if not all(r["synthetic"] is True for r in rows):
        raise ValueError("Fictional examples only")
    return list(zip(rows, cached("E6B", cohort, rows, True), strict=True))
