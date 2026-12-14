import os
import subprocess
import sys

from src.data.loader import LABELS
from src.phase3.data import subset
from store import ROOT, bundle, get, record, require, restore, status
from worker import ALL


def setup():
    restore()
    sets = [subset(s) for s in ("calibration", "reporting", "challenge")]
    require(list(map(len, sets)) == [1000, 4000, 500], "Wrong cohort sizes")
    require(
        {r["template_id"] for r in sets[0]}.isdisjoint(
            r["template_id"] for r in sets[1]
        ),
        "Template leakage",
    )
    cfg = get(ROOT / "configs/kaggle.json")
    require(cfg["schema"] == LABELS and len(LABELS) == 18, "Wrong schema")
    for mapping in cfg["prompts"].values():
        require(set(mapping.values()) <= set(LABELS) | {None}, "Label mismatch")
    print("Validated cohorts", list(map(len, sets)), LABELS)


def execute(names, env=None):
    for n in names:
        interpreter = Path(env) / "bin/python" if env else Path(sys.executable)
        if not interpreter.exists():
            interpreter = Path(sys.executable)
        code = subprocess.run(
            [str(interpreter), "-u", str(ROOT / "worker.py"), n],
            cwd=ROOT,
            env=dict(
                os.environ,
                PYTHONHASHSEED="42",
                HF_HUB_DISABLE_TELEMETRY="1",
                TOKENIZERS_PARALLELISM="false",
                USE_TF="0",
                USE_FLAX="0",
            ),
        ).returncode
        if code:
            status(n, "failed", reason=f"Worker exit {code}")
        bundle(ALL)
    return {n: record(n)["status"] for n in names}


from pathlib import Path
