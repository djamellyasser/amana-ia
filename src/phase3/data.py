import json
import random
import re
from collections import Counter, defaultdict
from hashlib import sha256

from src.data.loader import LABELS, ROOT
from src.v2.common import load

OUT = ROOT / "results/phase3"
PART = OUT / "partitions"


def partition(rows):
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        groups[r["template_id"]].append(i)
    rng = random.Random(42)
    keys = list(groups)
    best = None
    for _ in range(6000):
        rng.shuffle(keys)
        ix = []
        for k in keys:
            if len(ix) + len(groups[k]) > 1000:
                continue
            ix.extend(groups[k])
        if len(ix) != 1000:
            continue
        lang = Counter(rows[i]["language"] for i in ix)
        topics = Counter(rows[i]["document_type"] for i in ix)
        if len(topics) != 8:
            continue
        score = (
            sum(abs(v - 200) for v in lang.values())
            + sum(abs(v - 125) for v in topics.values()) * 0.25
            + abs(sum(not rows[i]["entities"] for i in ix) - 120)
        )
        if best is None or score < best[0]:
            best = (score, ix)
    if best is None:
        raise ValueError("No balanced grouped split")
    ids = {rows[i]["id"] for i in best[1]}
    return {
        "calibration": [r for r in rows if r["id"] in ids],
        "reporting": [r for r in rows if r["id"] not in ids],
    }


def prepare():
    summary = {}
    for name, rows in partition(list(load("V2"))).items():
        data = "".join(r["id"] + "\n" for r in rows).encode()
        (PART / f"{name}.txt").write_bytes(data)
        summary[name] = dict(
            sha256=sha256(data).hexdigest(),
            documents=len(rows),
            groups=len(set(r["template_id"] for r in rows)),
            languages=Counter(r["language"] for r in rows),
            entities=Counter(e["label"] for r in rows for e in r["entities"]),
            negative=sum(not r["entities"] for r in rows),
        )
        assert set(summary[name]["entities"]) == set(LABELS)
    (PART / "manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf8")


def subset(name):
    if name == "challenge":
        return list(load("challenge"))
    if name not in ("calibration", "reporting"):
        raise ValueError(name)
    data = (PART / f"{name}.txt").read_bytes()
    assert (
        sha256(data).hexdigest()
        == json.loads((PART / "manifest.json").read_text("utf8"))[name]["sha256"]
    )
    ids = set(data.decode().splitlines())
    rows = [r for r in load("V2") if r["id"] in ids]
    assert len(rows) == len(ids)
    return rows


def vocabulary():
    values = defaultdict(set)
    for row in load("V2", "train"):
        for e in row["entities"]:
            values[e["label"]].add(e["text"])
    return values


def contexts(rows):
    # Scorer-only surface proxy. Sidecars are outside this phase's input allowlist.
    return [
        [
            dict(
                kind="explicit"
                if re.search(r"(?:[:=—]\s*|\s{2,})$", r["text"][: e["start"]])
                or re.match(r"\s*←", r["text"][e["end"] :])
                else "implicit"
            )
            for e in r["entities"]
        ]
        for r in rows
    ]


if __name__ == "__main__":
    prepare()
