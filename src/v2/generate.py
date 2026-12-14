import json
from collections import Counter, defaultdict
from hashlib import sha256
from random import Random

from .common import DATA, LANGS, TOPICS, dumps, render, validate
from .finance import financial
from .lexicon import draw, inventory
from .templates import GREET, STYLES, pattern

LEXICAL = {"PERSON", "PROFESSION", "LOCATION", "ADDRESS"}


def generate():
    if (DATA / "manifest.json").exists():
        return json.loads((DATA / "manifest.json").read_text("utf8"))
    if any(DATA.glob("*.jsonl")):
        raise FileExistsError(
            "Existing release data without manifest. Use a fresh destination."
        )
    r = Random(42)
    seen = set()
    cache = defaultdict(dict)
    candidates = {}
    summary = {"inventory": inventory(), "splits": {}}
    ids = set()
    DATA.mkdir(exist_ok=True)
    for split, n in [("train", 40000), ("dev", 5000), ("test", 5000)]:
        plan = [(i, t) for i in range(5) for t in TOPICS] * (n // 40)
        r.shuffle(plan)
        styles = STYLES * (n // 20)
        r.shuffle(styles)
        flags = [True] * (n * 12 // 100) + [False] * (n * 88 // 100)
        r.shuffle(flags)
        strata = [(a, b) for a in [0, 0, 1, 1, 1] for b in [0, 1]] * (n // 10)
        r.shuffle(strata)
        labels = Counter()
        digest = sha256()
        path = DATA / f"{split}.jsonl"
        with (
            path.open("w", encoding="utf8") as f,
            path.with_suffix(".meta.jsonl").open("w", encoding="utf8") as m,
        ):
            for j, ((i, topic), style, negative, (u, h)) in enumerate(
                zip(plan, styles, flags, strata, strict=True)
            ):
                part = split if u else "train"
                novel = {"train": 0, "dev": 2, "test": 3}[split] if h else 0
                lang = LANGS[i]
                for attempt in range(100):
                    fmt, info = pattern(r, topic, i, style, negative, novel)
                    script = int(i in (1, 2) or i == 4 and r.random() < 0.5)
                    values = financial(r, lang) if not negative else {}
                    families = {}
                    for key in ["PERSON", "OTHER", "LOCATION", "PROFESSION", "ADDRESS"]:
                        if "{" + key + "}" not in fmt:
                            continue
                        k = "PERSON" if key == "OTHER" else key
                        group = cache[k, script]
                        for _ in range(100):
                            if split != "train" and part == "train":
                                v, family = r.choice(candidates[k, script])
                            else:
                                family, v = draw(r, k, part, script)
                            if key != "OTHER" or v != values["PERSON"]:
                                break
                        assert split == "train" or ((v in group) == (part == "train"))
                        if split == "train":
                            group[v] = family
                        families[key] = family
                        values[key] = v
                    text, entities, keys = render(fmt, values)
                    if text not in seen:
                        break
                else:
                    raise ValueError("duplicate exhaustion")
                seen.add(text)
                identity = f"V2-{split}-{j:05}"
                row = dict(
                    id=identity,
                    split=split,
                    language=lang,
                    document_type=topic,
                    template_id=f"{topic}-{style}-{novel}",
                    synthetic=True,
                    text=text,
                    entities=entities,
                )
                assert not validate(row) and identity not in ids
                ids.add(identity)
                assert bool(entities) != negative and len(info) == len(entities)
                assert topic == "loan" or "LOAN_AMOUNT" not in keys
                assert sum(text.count(g + ", ") for g in GREET[i].split("|")) <= 1
                if topic == "transfer" and not negative:
                    assert values["PERSON"] != values["OTHER"]
                labels.update(e["label"] for e in entities)
                meta = dict(
                    id=identity,
                    style=style,
                    lexical_partition=part,
                    cue_partition=split if novel else "train",
                    contexts=[
                        dict(kind=a, cue=b, role=k, family=families.get(k))
                        for (a, b), k in zip(info, keys)
                    ],
                )
                line = dumps(row)
                assert json.loads(line) == row
                digest.update(line.encode())
                f.write(line)
                m.write(dumps(meta))
        if split == "train":
            candidates = {k: list(g.items()) for k, g in cache.items()}
        assert len(labels) == 18
        summary["splits"][split] = dict(
            documents=n,
            negative=sum(flags),
            mentions=sum(labels.values()),
            styles=dict(Counter(styles)),
            sha256=digest.hexdigest(),
        )
    (DATA / "manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    return summary


if __name__ == "__main__":
    print(generate())
