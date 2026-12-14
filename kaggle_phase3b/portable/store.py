"""Hash-bound, offset-only, data-only checkpoints. No pickle or dynamic imports from result archives."""

import json
import os
import zipfile
from pathlib import Path

from verify_package import digest, listing, require, safe_name

ROOT = Path(__file__).resolve().parent
OUT = Path(os.getenv("AMAN_OUTPUT", ROOT.parent / "amanai_results"))
INPUTS = Path(os.getenv("AMAN_INPUT", "/kaggle/input"))
FINAL = OUT.parent / "AmanAI_Phase3B_Results.zip"
SOURCE = digest((ROOT / "export_manifest.json").read_bytes())


def enc(x):
    return json.dumps(
        x, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode()


def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(raw)
    tmp.replace(path)


def js(path, x):
    write(path, enc(x))


def get(path):
    return json.loads(path.read_bytes())


def fingerprint(x):
    return digest(enc(x))


def status(name, state, **details):
    print(name, state, details.get("reason", ""), flush=True)
    js(
        OUT / "status" / f"{name}.json",
        dict(name=name, status=state, source=SOURCE, **details),
    )


def record(name):
    p = OUT / "status" / f"{name}.json"
    if p.exists():
        x = get(p)
        if x.get("source") == SOURCE:
            return x
    return dict(name=name, status="skipped", reason="Not run", source=SOURCE)


def valid(name, key=None):
    r = record(name)
    if r["status"] != "completed" or key and r.get("key") != key:
        return False
    return bool(r.get("artifacts")) and all(
        (OUT / safe_name(f)).is_file() and digest((OUT / f).read_bytes()) == h
        for f, h in r["artifacts"].items()
    )


def finish(name, config, files):
    cfg = OUT / "configs" / f"{name}.json"
    js(cfg, config)
    artifacts = {
        p.relative_to(OUT).as_posix(): digest(p.read_bytes()) for p in files + [cfg]
    }
    status(name, "completed", key=fingerprint(config), artifacts=artifacts)


def permitted(k):
    safe_name(k)
    require(
        k == "experiment_manifest.json"
        or k.split("/")[0]
        in {
            "status",
            "predictions",
            "results",
            "reports",
            "configs",
            "figures",
            "environment",
            "checkpoints",
        }
        and Path(k).suffix
        in {".json", ".jsonl", ".csv", ".md", ".pdf", ".png", ".txt"},
        "Unexpected result path " + k,
    )


def verify_result(read, keys, expected):
    root = json.loads(read("experiment_manifest.json"))
    require(root["source"] == expected, "Return package is for another input")
    require(
        set(keys) == set(root["files"]) | {"experiment_manifest.json"},
        "Unexpected results",
    )
    for k, h in root["files"].items():
        permitted(k)
        require(digest(read(k)) == h, "Corrupt result " + k)
    for name, r in root["experiments"].items():
        require(
            name == r["name"]
            and r["source"] == expected
            and r["status"] in {"completed", "failed", "skipped"},
            "Invalid experiment status",
        )
        if r["status"] == "completed":
            require(
                json.loads(read("status/" + name + ".json")) == r, "Status mismatch"
            )
            for k, h in r["artifacts"].items():
                require(root["files"].get(k) == h, "Checkpoint mismatch")
    return root


def restore():
    # Only restore verified data files from this package. Never execute old code.
    def copy(read, keys):
        root = verify_result(read, keys, SOURCE)
        for n, r in root["experiments"].items():
            if r["status"] != "completed" or valid(n):
                continue
            for k in r["artifacts"]:
                write(OUT / k, read(k))
            js(OUT / "status" / f"{safe_name(n)}.json", r)
            print("Restored", n)

    for archive in INPUTS.rglob("AmanAI_Phase3B_Results*.zip"):
        try:
            with zipfile.ZipFile(archive) as z:
                copy(z.read, listing(z))
        except Exception as e:
            print("Ignoring incompatible results", str(e)[:150])
    for p in INPUTS.rglob("experiment_manifest.json"):
        try:
            folder = p.parent

            def read(k):
                f = folder / safe_name(k)
                require(
                    f.resolve().is_relative_to(folder.resolve()), "Link outside results"
                )
                return f.read_bytes()

            copy(read, set(get(p)["files"]) | {p.name})
        except Exception as e:
            print("Ignoring incompatible checkpoint", str(e)[:150])


def bundle(names, extra=()):
    records = {n: record(n) for n in names}
    files = set()
    for name, r in records.items():
        if r["status"] == "completed":
            require(valid(name), "Invalid cached " + name)
            files.update(r["artifacts"])
        if (OUT / "status" / f"{name}.json").exists() and get(
            OUT / "status" / f"{name}.json"
        ) == r:
            files.add("status/" + name + ".json")
    files.update(p.relative_to(OUT).as_posix() for p in extra)
    hashes = {k: digest((OUT / k).read_bytes()) for k in sorted(files)}
    js(
        OUT / "experiment_manifest.json",
        dict(source=SOURCE, experiments=records, files=hashes, format=1),
    )
    temp = FINAL.with_suffix(".tmp")
    with zipfile.ZipFile(
        temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=3
    ) as z:
        for k in [*hashes, "experiment_manifest.json"]:
            z.write(OUT / k, k)
    temp.replace(FINAL)
