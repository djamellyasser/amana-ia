"""Verify and import a Phase 3B result archive into a new content-addressed directory."""

import argparse
import json
import tempfile
import zipfile
from pathlib import Path

from verify_package import MANIFEST, digest, listing, require, safe_name


def import_result(archive, repo):
    here = Path(__file__).resolve().parent
    expected = digest((here / MANIFEST).read_bytes())
    with zipfile.ZipFile(archive) as z:
        members = listing(z)
        raw = z.read("experiment_manifest.json")
        manifest = json.loads(raw)
        require(
            manifest["source"] == expected and manifest["format"] == 1,
            "Result comes from a different package",
        )
        require(
            set(manifest["files"]) | {"experiment_manifest.json"} == set(members),
            "Manifest inventory mismatch",
        )
        root = Path(repo).resolve() / "results" / "phase3b"
        require(
            root.resolve().is_relative_to(Path(repo).resolve())
            and not root.is_symlink(),
            "Unsafe destination",
        )
        root.mkdir(exist_ok=True, parents=True)
        dest = root / digest(raw)[:16]
        if dest.exists():
            raise FileExistsError("Already imported. No files overwritten.")
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            stage = Path(tmp) / "payload"
            stage.mkdir()
            (stage / "experiment_manifest.json").write_bytes(raw)
            for k, h in manifest["files"].items():
                safe_name(k)
                require(
                    k.split("/")[0]
                    in {
                        "status",
                        "results",
                        "reports",
                        "predictions",
                        "checkpoints",
                        "configs",
                        "environment",
                        "figures",
                    }
                    and Path(k).suffix
                    in {".json", ".csv", ".jsonl", ".md", ".txt", ".pdf", ".png"},
                    "Unexpected file type",
                )
                data = z.read(k)
                require(digest(data) == h, "Hash mismatch " + k)
                target = stage / k
                target.parent.mkdir(exist_ok=True, parents=True)
                target.write_bytes(data)
            for name, r in manifest["experiments"].items():
                require(
                    name == safe_name(name)
                    and name == r["name"]
                    and r["source"] == expected
                    and r["status"] in {"failed", "skipped", "completed"},
                    "Invalid status",
                )
                if r["status"] == "completed":
                    require(
                        json.loads(z.read("status/" + name + ".json")) == r,
                        "Status mismatch",
                    )
                    for path, h in r["artifacts"].items():
                        require(manifest["files"].get(path) == h, "Missing artifact")
                    cfg = z.read(f"configs/{name}.json")
                    require(digest(cfg) == r["key"], "Incompatible configuration")
            stage.rename(dest)
        return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument(
        "--repo", type=Path, default=Path(__file__).resolve().parent.parent
    )
    args = parser.parse_args()
    print(import_result(args.archive, args.repo))
