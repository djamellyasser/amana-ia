"""Subprocess boundaries release model weights before starting the next experiment."""

import importlib.util
import json
import os
import subprocess
import sys

from .benchmark import combine
from .data import OUT, prepare
from .optional import LOCK, select

BASE = ["E1", "E2", "E3a", "E3b", "E4", "C", "E2+C", "E4+C"]


def run(reuse=False):
    prepare()
    names = []

    def call(module, name):
        subprocess.run(
            [sys.executable, "-m", "src.phase3." + module, name],
            check=True,
            env=dict(
                os.environ,
                HF_HUB_OFFLINE="1",
                HF_HUB_DISABLE_TELEMETRY="1",
                CUDA_VISIBLE_DEVICES="",
                PYTHONHASHSEED="42",
            ),
        )

    for name in BASE:
        if not reuse:
            call("benchmark", name)
        names.append(name)
    status = {}
    locked = json.loads(LOCK.read_text()) if LOCK.exists() else {}
    choices = []
    specs = {
        "E5a": ("presidio_analyzer spacy en_core_web_lg", ""),
        "E5b": ("presidio_analyzer spacy fr_core_news_sm", ""),
        "E6": ("gliner torch transformers", "gliner"),
        "E7": ("torch transformers", "xlmr"),
        "E7d": ("torch transformers", "distil"),
    }
    for name, (packages, key) in specs.items():
        missing = [p for p in packages.split() if importlib.util.find_spec(p) is None]
        if key and key not in locked:
            missing.append("checkpoint " + key)
        if missing:
            status[name] = "Missing " + ", ".join(missing)
            continue
        if key:
            try:
                call("optional", name)
                folder = "gliner" if name == "E6" else "xlmr"
                choices.append(
                    json.loads((OUT / folder / f"{name}_choice.json").read_text())
                )
            except subprocess.CalledProcessError:
                status[name] = "Calibration failed. See local process error."
    if choices:
        (OUT / "hybrid/selection.json").write_text(
            json.dumps(select(choices), indent=2), encoding="utf8"
        )
    for name, dependent in [
        ("E5a", None),
        ("E5b", None),
        ("E6", None),
        ("E7", None),
        ("E7d", None),
        ("E8", "E6"),
        ("E9", "E7"),
        ("E9d", "E7d"),
        ("E10", "selection"),
    ]:
        if name in status:
            continue
        if dependent and (
            dependent in status or dependent == "selection" and not choices
        ):
            status[name] = "No calibrated " + dependent
            continue
        try:
            call("benchmark", name)
        except subprocess.CalledProcessError:
            status[name] = "Inference worker failed"
            continue
        names.append(name)
        status[name] = "complete"
    for folder, prefix in [
        ("presidio", "E5"),
        ("gliner", "E6"),
        ("xlmr", "E7"),
        ("hybrid", ("E8", "E9", "E10")),
    ]:
        (OUT / folder / "status.json").write_text(
            json.dumps(
                {k: v for k, v in status.items() if k.startswith(prefix)}, indent=2
            ),
            encoding="utf8",
        )
    combine(names)
    (OUT / "runtime/status.json").write_text(
        json.dumps(status, indent=2), encoding="utf8"
    )
    print(status)


if __name__ == "__main__":
    run("--reuse" in sys.argv)
