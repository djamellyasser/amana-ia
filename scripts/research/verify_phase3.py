from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import nbformat
import pandas as pd
from PIL import Image

from src.phase3.data import OUT, subset


def verify():
    for line in (OUT / "runtime/before.sha256").read_text("utf8").splitlines():
        digest, name = line.split("  ", 1)
        assert "test.jsonl" not in name
        assert sha256((ROOT / name).read_bytes()).hexdigest() == digest
    for i in range(9, 15):
        book = nbformat.read(next((ROOT / "notebooks").glob(f"{i:02}_*.ipynb")), 4)
        nbformat.validate(book)
        for c in book.cells:
            if c.cell_type == "code":
                assert c.execution_count and c.outputs
                assert all(
                    o.output_type != "error" and o.get("name") != "stderr"
                    for o in c.outputs
                )
    for p in (OUT / "figures").glob("*.png"):
        with Image.open(p) as im:
            assert round(im.info["dpi"][0]) == 300
            im.verify()
        assert p.with_suffix(".pdf").read_bytes().startswith(b"%PDF")

    def get(k):
        return pd.read_csv(OUT / "comparison" / f"{k}.csv")

    overview = get("overall_metrics")
    for cohort in ("reporting", "challenge"):
        rows = subset(cohort)
        n = sum(len(r["entities"]) for r in rows)
        for r in overview[overview.dataset == cohort].itertuples():
            if r.scope == "all":
                assert n == r.tp + r.fn
            assert r.negative_docs == sum(not x["entities"] for x in rows)
            for name in [
                "per_entity_metrics",
                "per_language_metrics",
                "per_document_metrics",
            ]:
                frame = get(name)
                frame = frame[
                    (frame.dataset == cohort) & (frame.experiment == r.experiment)
                ]
                if name == "per_entity_metrics":
                    frame = frame[frame.label.isin(r.labels.split())]
                else:
                    frame = frame[frame.scope == r.scope]
                assert list(frame[["tp", "fp", "fn"]].sum()) == [r.tp, r.fp, r.fn]
    for label in ["NIN", "RIB", "RIP", "CARD_NUMBER", "CCP", "NIF"]:
        t = get("per_entity_metrics")
        t = t[
            (t.label == label)
            & (t.dataset == "reporting")
            & t.experiment.isin(["E2", "E4", "E4+C"])
        ]
        assert len(t[["tp", "fp", "fn"]].drop_duplicates()) == 1
    print(
        len(overview),
        "score rows verified. Historical hashes, figures, notebook outputs and subgroup counts verified.",
    )


if __name__ == "__main__":
    verify()
