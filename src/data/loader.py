import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
LABELS = list(json.loads((ROOT / "schema.json").read_text("utf8")))
SPLITS = ("train", "dev")


def records(split, issues=None):
    if split not in SPLITS:
        raise ValueError("Only train and dev are open")
    with (ROOT / "data" / f"{split}.jsonl").open("rb") as stream:
        for line in stream:
            try:
                yield json.loads(line.decode("utf8"))
            except (UnicodeError, json.JSONDecodeError):
                if issues is None:
                    raise
                issues["invalid_json"] += 1


def save(section, name, rows):
    df = pd.DataFrame(rows)
    path = ROOT / "results" / section / name
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path.with_suffix(".csv"), index=False, encoding="utf8")
    df.to_json(path.with_suffix(".json"), orient="records", indent=2, force_ascii=False)
    return df
