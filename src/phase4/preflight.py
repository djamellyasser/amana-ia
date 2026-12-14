import json
import sys
import zipfile
from pathlib import Path as P

sys.path.insert(0, "kaggle_phase3b")
from import_results import digest, import_result, listing


def run():
    a = P("AmanAI_Phase3B_Results.zip")
    if not a.exists():
        a = P("..") / a
    with zipfile.ZipFile(a) as z:
        names = listing(z)
        raw = z.read("experiment_manifest.json")
        m = json.loads(raw)
        x = P("kaggle_phase3b/export_manifest.json").read_bytes()
        assert m["source"] == digest(x) and json.loads(
            z.read("configs/export_manifest.json")
        ) == json.loads(x)
        assert set(names) == set(m["files"]) | {"experiment_manifest.json"}
        for k, h in m["files"].items():
            assert digest(z.read(k)) == h, k
        assert len(m["experiments"]) == 18
        for k, v in m["experiments"].items():
            assert (
                v["status"] == "completed"
                and json.loads(z.read("status/" + k + ".json")) == v
                and digest(z.read("configs/" + k + ".json")) == v["key"]
            )
            assert all(m["files"][f] == h for f, h in v["artifacts"].items())
        for k, v in json.loads(x)["files"].items():
            if k.startswith(
                (
                    "data_v2/",
                    "challenge_v2/",
                    "results/phase3/",
                    "src/",
                    "schema.json",
                    "configs/regex",
                )
            ):
                assert "test" not in k and digest(P(k).read_bytes()) == v["sha256"], k

        def docs(k, n):
            d = {r["id"]: len(r["text"]) for r in map(json.loads, open(k + ".jsonl"))}
            assert len(d) == n
            return d

        docs("data_v2/train", 40000)
        d = docs("data_v2/dev", 5000)
        sets = {"challenge": docs("challenge_v2/challenge_dev", 500)}
        for s, n in [("calibration", 1000), ("reporting", 4000)]:
            sets[s] = {
                i: d[i]
                for i in open("results/phase3/partitions/" + s + ".txt")
                .read()
                .splitlines()
            }
            assert len(sets[s]) == n
        assert sets["calibration"].keys() | sets["reporting"].keys() == d.keys()
        for k in names:
            if k.startswith("predictions/"):
                rows = list(map(json.loads, z.open(k)))
                group = sets[k.split("_")[1].split(".")[0]]
                assert [r["id"] for r in rows] == list(group), k
                for r in rows:
                    for e in r["spans"]:
                        assert (
                            0 <= e["start"] < e["end"] <= group[r["id"]]
                            and e["label"] in labels
                            and e["source"]
                            and (e["confidence"] is None or 0 <= e["confidence"] <= 1)
                        ), k
        dest = P("results/phase3b") / digest(raw)[:16]
        if not dest.exists():
            import_result(a, ".")
        for k, h in m["files"].items():
            assert digest((dest / k).read_bytes()) == h
        print(dest)


labels = json.load(open("schema.json"))
if __name__ == "__main__":
    run()
