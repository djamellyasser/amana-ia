"""Standalone input verifier. This file is also embedded in the Kaggle notebook."""

import hashlib
import json
import stat
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

INPUT = "AmanAI_Phase3B_Input.zip"
MANIFEST = "export_manifest.json"
DATA_COUNTS = {
    "data_v2/train.jsonl": 40000,
    "data_v2/dev.jsonl": 5000,
    "challenge_v2/challenge_dev.jsonl": 500,
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(cond, why):
    if not cond:
        raise ValueError(why)


def safe_name(name):
    p = PurePosixPath(name)
    require(
        name
        and not p.is_absolute()
        and name == str(p)
        and ".." not in p.parts
        and "\\" not in name
        and ":" not in name
        and not any(x.startswith(".") for x in p.parts),
        f"Unsafe path {name!r}",
    )
    require(
        "test.jsonl" not in name.lower() and "__pycache__" not in p.parts,
        "Forbidden input",
    )
    return name


def listing(z):
    members = {}
    for x in z.infolist():
        safe_name(x.filename.rstrip("/"))
        require(not stat.S_ISLNK(x.external_attr >> 16), "Archive link")
        if x.is_dir():
            continue
        require(x.filename not in members, "Duplicate archive entry")
        members[x.filename] = x.file_size
    require(
        len(members) < 2000 and sum(members.values()) < 1_500_000_000,
        "Package size limit",
    )
    return members


def validate_manifest(raw, expected):
    require(
        digest(raw) == expected,
        "Unexpected manifest. Use the matching notebook and input.",
    )
    manifest = json.loads(raw)
    files = manifest["files"]
    require(
        {k for k in files if k.endswith(".jsonl")} == set(DATA_COUNTS),
        "Unexpected dataset selection",
    )
    for k in files:
        safe_name(k)
    return manifest


def inspect_input(source, expected, target=None):
    source = Path(source)

    def validate(read, sizes):
        manifest = validate_manifest(read(MANIFEST), expected)
        files = manifest["files"]
        if sizes is not None:
            require(
                set(sizes) == set(files) | {MANIFEST},
                "Archive files differ from manifest",
            )
        partitions = {}
        for name, meta in files.items():
            if sizes is not None:
                require(sizes[name] == meta["bytes"], "Invalid file size")
            raw = read(name)
            require(
                len(raw) == meta["bytes"] and digest(raw) == meta["sha256"],
                "Modified " + name,
            )
            if name in DATA_COUNTS:
                require(
                    len(raw.splitlines()) == DATA_COUNTS[name] == meta["rows"],
                    "Row count " + name,
                )
            if name.startswith("results/phase3/partitions/"):
                partitions[Path(name).stem] = raw
            if name.endswith(".py"):
                compile(raw, name, "exec")
            if target is not None:
                f = Path(target) / name
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(raw)
        p = json.loads(partitions["manifest"])
        for key, n in [("calibration", 1000), ("reporting", 4000)]:
            require(
                digest(partitions[key]) == p[key]["sha256"]
                and len(set(partitions[key].splitlines())) == n,
                "Partition mismatch",
            )
        require(
            set(partitions["reporting"].splitlines()).isdisjoint(
                partitions["calibration"].splitlines()
            ),
            "Overlapping IDs",
        )
        if target is not None:
            (Path(target) / MANIFEST).write_bytes(read(MANIFEST))
        return manifest

    if source.is_file():
        with zipfile.ZipFile(source) as z:
            return validate(z.read, listing(z))

    def read(k):
        f = source / k
        require(
            f.resolve().is_relative_to(source.resolve()) and not f.is_symlink(),
            "External path",
        )
        return f.read_bytes()

    return validate(read, None)


def discover(inputs, working, expected):
    inputs = Path(inputs)
    working = Path(working)
    working.mkdir(exist_ok=True, parents=True)
    dest = working / "amanai"
    candidates = [x.parent for x in inputs.rglob(MANIFEST)] + list(inputs.rglob(INPUT))
    errors = []
    for source in candidates:
        try:
            with tempfile.TemporaryDirectory(dir=working) as tmp:
                stage = Path(tmp) / "payload"
                inspect_input(source, expected, stage)
                if dest.exists():
                    require(
                        not dest.is_symlink() and (dest / MANIFEST).is_file(),
                        "Refusing to replace unrelated working directory",
                    )
                    dest.rename(Path(tmp) / "previous")
                stage.rename(dest)
            return dest
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as ex:
            errors.append(str(ex))
    raise RuntimeError("Attach the Phase3B Input dataset. " + str(errors))


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    manifest = inspect_input(
        Path(sys.argv[1]) if len(sys.argv) > 1 else here / INPUT,
        digest((here / MANIFEST).read_bytes()),
    )
    print("Verified", len(manifest["files"]), "files including", DATA_COUNTS)
