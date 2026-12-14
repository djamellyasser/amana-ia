from collections import Counter, defaultdict

import numpy as np
import pandas as pd
import regex

from .loader import LABELS, SPLITS, records, save


def analyze():
    scripts = [
        regex.compile(r"[\p{L}&&\p{sc=" + script + "}]", regex.V1)
        for script in ("Arabic", "Latin")
    ]
    token = regex.compile(r"[\p{L}\p{M}\d]+")
    docs = []
    mentions = []
    vocab = defaultdict(Counter)
    matrices = []
    summary = []
    for split in SPLITS:
        texts = set()
        values = set()
        matrix = pd.DataFrame(0, index=LABELS, columns=LABELS).to_numpy(copy=True)
        for row in records(split):
            s, es, lang = row["text"], row["entities"], row["language"]
            texts.add(s)
            ar, la = [len(p.findall(s)) for p in scripts]
            vocab[split, lang].update(token.findall(s.casefold()))
            pairs = [(e["label"], e["text"]) for e in es]
            people = {v for l, v in pairs if l == "PERSON"}
            indices = list({LABELS.index(l) for l, v in pairs})
            if indices:
                matrix[np.ix_(indices, indices)] += 1
            for l, v in pairs:
                values.add(v)
                mentions.append((split, lang, l, v))
            docs.append(
                dict(
                    split=split,
                    language=lang,
                    topic=row["document_type"],
                    chars=len(s),
                    words=len(s.split()),
                    entities=len(es),
                    negative=int(not es),
                    repeated=int(len(set(pairs)) < len(pairs)),
                    multi=int(len(people) > 1),
                    arabic=ar,
                    latin=la,
                    digits=sum(c.isdecimal() for c in s),
                    mixed=int(bool(ar and la)),
                )
            )
        matrices.extend(
            dict(split=split, label=l, **dict(zip(LABELS, line)))
            for l, line in zip(LABELS, matrix)
        )
        summary.append(
            dict(split=split, unique_documents=len(texts), unique_values=len(values))
        )
    d = pd.DataFrame(docs)
    m = pd.DataFrame(mentions, columns=["split", "language", "label", "value"])
    out = {}

    def emit(name, frame):
        out[name] = save("eda", name, frame)

    general = d.groupby("split").agg(
        documents=("chars", "size"),
        annotations=("entities", "sum"),
        mean=("entities", "mean"),
        minimum=("entities", "min"),
        maximum=("entities", "max"),
        negative=("negative", "sum"),
        repeated=("repeated", "sum"),
        multi_person=("multi", "sum"),
    )
    emit("general", pd.DataFrame(summary).join(general, on="split"))
    for key in ["language", "topic"]:
        g = d.groupby(["split", key])
        f = g.agg(
            documents=("chars", "size"),
            mean_chars=("chars", "mean"),
            median_chars=("chars", "median"),
            mean_words=("words", "mean"),
            mean_entities=("entities", "mean"),
            mixed_docs=("mixed", "sum"),
        )
        f["percent"] = 100 * f.documents / f.groupby(level=0).documents.transform("sum")
        if key == "language":
            for col in ["arabic", "latin", "digits"]:
                f[col + "_pct"] = 100 * g[col].sum() / g.chars.sum()
            f["tokens"] = [vocab[k].total() for k in f.index]
            f["types"] = [len(vocab[k]) for k in f.index]
            f["ttr"] = f.types / f.tokens
        emit(key, f.reset_index())
    emit(
        "lengths",
        pd.concat(
            [
                d.groupby("split")[c]
                .describe(percentiles=[0.25, 0.5, 0.75, 0.9, 0.95, 0.99])
                .assign(unit=c)
                for c in ["chars", "words"]
            ]
        ).reset_index(),
    )
    emit(
        "distribution",
        d.groupby(["split", "chars", "words", "entities"])
        .size()
        .reset_index(name="documents"),
    )
    f = m.groupby(["split", "label"]).value.agg(["size", "nunique"])
    f["diversity"] = f["nunique"] / f["size"]
    f["percent"] = 100 * f["size"] / f.groupby(level=0)["size"].transform("sum")
    emit("entity", f.reset_index())
    emit("entity_language", pd.crosstab([m.split, m.label], m.language).reset_index())
    emit("cooccurrence", matrices)
    return out, d
