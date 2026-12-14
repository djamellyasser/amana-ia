"""Cross-check saved outputs against each other without reading document text."""

from pathlib import Path
import os
import json
import csv
import nbformat
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def table(path):
    return json.loads((ROOT / "results" / (path + ".json")).read_text("utf8"))


def verify():
    os.chdir(ROOT)
    paths = sorted(Path("notebooks").glob("0[123]_*.ipynb"))
    assert len(paths) == 3
    embedded = 0
    for path in paths:
        nb = nbformat.read(path, as_version=4)
        nbformat.validate(nb)
        cells = [c for c in nb.cells if c.cell_type == "code"]
        for i, c in enumerate(cells, 1):
            assert c.execution_count == i and c.outputs
            for o in c.outputs:
                assert o.output_type != "error" and o.get("name") != "stderr"
                embedded += int("image/png" in o.get("data", {}))
    plots = list(Path("reports/figures").glob("*.png"))
    assert embedded == len(plots) >= 10
    for path in plots:
        with Image.open(path) as im:
            assert all(round(n) == 300 for n in im.info["dpi"])
            im.verify()
    for path in Path("results").glob("*/*.json"):
        data = json.loads(path.read_text("utf8"))
        with path.with_suffix(".csv").open(encoding="utf8") as f:
            assert sum(1 for _ in csv.DictReader(f)) == len(data)
    assert all(
        r["hash_matches"] and r["violations"] == 0 for r in table("quality/validation")
    )
    dev = next(r for r in table("eda/general") if r["split"] == "dev")
    assert (
        sum(r["dev_mentions"] for r in table("quality/leakage")) == dev["annotations"]
    )
    for row in table("regex/overall_metrics"):
        name = row["experiment"]
        if row["scope"] == "all":
            assert row["tp"] + row["fn"] == dev["annotations"]
            assert row["negative_docs"] == dev["negative"]
        for key in ["language", "document"]:
            parts = [
                r
                for r in table("regex/per_" + key + "_metrics")
                if r["experiment"] == name and r["scope"] == row["scope"]
            ]
            for col in ["tp", "fp", "fn"]:
                assert sum(r[col] for r in parts) == row[col]
    print(
        f"Validated {len(paths)} notebooks, {len(plots)} embedded figures, result pairs and score totals."
    )


if __name__ == "__main__":
    verify()
