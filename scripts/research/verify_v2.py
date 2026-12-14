"""Verify artifacts and summarize lexical forms without opening either test split."""

import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import nbformat
import pandas as pd
from PIL import Image

from src.data.loader import save
from src.v2.common import DATA, RESULT, ROOT, load
from src.v2.lexicon import POOLS


def coverage():
    by_root = defaultdict(set)
    for pool in POOLS.values():
        for root, pair in pool["family"]:
            for forms in pair:
                by_root[root].update(forms)
    forms = defaultdict(set)
    rows = []
    for split in ("train", "dev"):
        for row, m in zip(load("V2", split), load("V2", split, True), strict=True):
            for e, a in zip(row["entities"], m["contexts"], strict=True):
                key = e["label"]
                if not a["family"]:
                    continue
                forms[key].add(e["text"])
                forms[key + "_families"].add(a["family"])
                if key == "PERSON":
                    root = a["family"].split("/")[1]
                    family = max(
                        (v for v in by_root[root] if e["text"].endswith(" " + v)),
                        key=len,
                    )
                    forms["family"].add(family)
                    forms["first"].add(e["text"][: -len(family) - 1])
        rows.append(dict(through=split, **{k: len(v) for k, v in forms.items()}))
    print(save("v2/quality", "realized_lexicon", rows).to_string(index=False))


def verify():
    manifest = json.loads((DATA / "manifest.json").read_text("utf8"))
    for split in ("train", "dev"):
        assert (
            sha256((DATA / f"{split}.jsonl").read_bytes()).hexdigest()
            == manifest["splits"][split]["sha256"]
        )
    for n in range(4, 9):
        (path,) = (ROOT / "notebooks").glob(f"{n:02}_*.ipynb")
        doc = nbformat.read(path, 4)
        nbformat.validate(doc)
        cells = [c for c in doc.cells if c.cell_type == "code"]
        assert cells and all(c.execution_count and c.outputs for c in cells)
        outputs = [o for c in cells for o in c.outputs]
        assert any("image/png" in o.get("data", {}) for o in outputs)
        assert all(
            o.output_type != "error" and o.get("name") != "stderr" for o in outputs
        )
        with Image.open(RESULT / "figures" / f"{n:02}.png") as im:
            assert round(im.info["dpi"][0]) == 300
            im.verify()

    def frame(name):
        return pd.read_csv(RESULT / "generalization" / f"{name}.csv")

    overall = frame("overall_metrics")
    assert len(overall) == 30
    for version in ["V1", "V2", "challenge"]:
        expected = Counter(e["label"] for r in load(version) for e in r["entities"])
        for row in overall[overall.dataset == version].itertuples():
            if row.scope == "all":
                assert row.tp + row.fn == expected.total()
            for by in ["language", "document"]:
                parts = frame("per_" + by + "_metrics")
                parts = parts[
                    (parts.dataset == version)
                    & (parts.experiment == row.experiment)
                    & (parts.scope == row.scope)
                ]
                assert list(parts[["tp", "fp", "fn"]].sum()) == [row.tp, row.fp, row.fn]
            gaps = frame("strata")
            g = gaps[
                (gaps.dataset == version)
                & (gaps.experiment == row.experiment)
                & (gaps.group == row.scope)
            ].iloc[0]
            assert (
                g.seen_n + g.unseen_n == g.explicit_n + g.implicit_n == row.tp + row.fn
            )
            assert g.seen_tp + g.unseen_tp == g.explicit_tp + g.implicit_tp == row.tp
    print(
        "Verified five notebooks and figures, all 30 score rows, subgroup totals and stratum denominators."
    )


if __name__ == "__main__":
    coverage()
    verify()
