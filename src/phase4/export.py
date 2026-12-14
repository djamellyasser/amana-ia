"""Build and verify the allowlisted research export."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import nbformat
import pandas as pd
from PIL import Image

from .candidate_audit import K, R


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    manifest = R / "experiment_manifest.json"
    archive = Path("AmanAI_Phase4_Results.zip")
    source = Path("AmanAI_Phase3B_Results.zip")
    if not source.is_file():
        source = Path("..") / source
    files = [Path("scripts/research/run_phase4.sh")]
    for root, ext in [
        ("src/phase4", {".py"}),
        ("tests/phase4", {".py"}),
        ("reports/phase4", {".md"}),
        ("configs/phase4", {".json", ".txt"}),
        ("models/phase4", {".json", ".joblib"}),
        ("results/phase4", {".pdf", ".png", ".csv", ".json", ".txt"}),
    ]:
        files.extend(
            p
            for p in Path(root).rglob("*")
            if p.is_file()
            and p.suffix in ext
            and p != manifest
            and p.name != "E14b.joblib"
        )
    for i in range(15, 23):
        (path,) = Path("notebooks").glob(f"{i}_*.ipynb")
        book = nbformat.read(path, 4)
        nbformat.validate(book)
        assert all(
            c.execution_count
            and c.outputs
            and all(o.output_type != "error" for o in c.outputs)
            for c in book.cells
            if c.cell_type == "code"
        )
        files.append(path)
    assert len(list((R / "figures").glob("*.png"))) == 15
    for p in (R / "figures").glob("*.png"):
        with Image.open(p) as img:
            assert min(img.info["dpi"]) > 299
            img.verify()
        assert p.with_suffix(".pdf").read_bytes().startswith(b"%PDF")
    assert len(pd.read_csv(R / "historical_check.csv")) == 36
    summary = (R / "test_summary.txt").read_text().strip().splitlines()[-1]
    assert "passed" in summary and "failed" not in summary
    df = pd.read_csv(R / "ablation_results.csv")
    assert df.groupby("dataset").apply(lambda x: (x.tp + x.fn).nunique() == 1).all()
    assert len(df) == len(df[["experiment", "dataset"]].drop_duplicates())
    for f in files:
        assert not f.is_symlink() and f.resolve().is_relative_to(Path.cwd())
    data = dict(
        seed=42,
        python=sys.version,
        mode="cached expanded GLiNER; CPU downstream",
        historical_archive=digest(source.read_bytes()),
        historical_manifest=digest((K / "experiment_manifest.json").read_bytes()),
        partitions=json.loads(
            Path("results/phase3/partitions/manifest.json").read_text()
        ),
        training=40000,
        challenge=500,
        tests=summary,
        frozen=json.loads(Path("configs/phase4/fusion_policy.json").read_text()),
        experiments=sorted(df.experiment.unique()),
        task_tables=["money_metrics", "role_metrics", "format_metrics"],
        files={p.as_posix(): digest(p.read_bytes()) for p in sorted(files)},
    )
    manifest.write_text(json.dumps(data, indent=2))
    tmp = archive.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files + [manifest]):
            z.write(p, p.as_posix())
    with zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist())) == len(files) + 1
        assert json.loads(z.read(manifest.as_posix())) == data
        for name, sha in data["files"].items():
            assert digest(z.read(name)) == sha
    tmp.replace(archive)
    print(
        archive.resolve(),
        len(files) + 1,
        archive.stat().st_size,
        digest(archive.read_bytes()),
    )


if __name__ == "__main__":
    main()
