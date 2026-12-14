import json
import re

from src.data.loader import ROOT, records
from src.data.validation import validate as validate

DATA = ROOT / "data_v2"
CHALLENGE = ROOT / "challenge_v2"
RESULT = ROOT / "results/v2"
LANGS = "fr ar dz arabizi mixed".split()
TOPICS = "loan complaint transfer opening email statement support card".split()


def load(version, split="dev", meta=False):
    if split not in ("train", "dev"):
        raise ValueError("sealed")
    if version == "V1" and not meta:
        yield from records(split)
        return
    if version == "challenge" and split == "dev":
        path = CHALLENGE / "challenge_dev"
    elif version == "V2":
        path = DATA / split
    else:
        raise ValueError(version)
    with path.with_suffix(".meta.jsonl" if meta else ".jsonl").open(
        encoding="utf8"
    ) as f:
        for line in f:
            yield json.loads(line)


def dumps(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n"


def render(pattern, values):
    text = ""
    entities = []
    ids = {}
    keys = []
    for token in re.split(r"(\{[A-Z_]+\})", pattern):
        if not token.startswith("{"):
            text += token
            continue
        key = token[1:-1]
        label = "PERSON" if key == "OTHER" else key
        v = values[key]
        eid = ids.setdefault(
            (label, v), label + "_" + str(1 + sum(l == label for l, _ in ids))
        )
        entities.append(
            dict(
                label=label,
                start=len(text),
                end=len(text) + len(v),
                text=v,
                entity_id=eid,
            )
        )
        text += v
        keys.append(key)
    return text, entities, keys
