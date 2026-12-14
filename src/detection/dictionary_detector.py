"""Training-only surface dictionary with optional grapheme-safe normalization."""

import unicodedata
from collections import defaultdict
from functools import lru_cache

import regex

WORDS = regex.compile(r"\w+")
CLUSTERS = regex.compile(r"\X")


@lru_cache(maxsize=4096)
def fold(c):
    if c.isspace():
        return " "
    return (
        "".join(
            x
            for x in unicodedata.normalize("NFKD", c.casefold())
            if unicodedata.category(x) != "Mn" and x != "ـ"
        )
        .replace("ى", "ي")
        .replace("’", "'")
        .replace("‑", "-")
    )


def normalize(text):
    chars = []
    offsets = []
    for m in CLUSTERS.finditer(text):
        v = fold(m[0])
        if v == " " and chars and chars[-1] == " ":
            offsets[-1] = (offsets[-1][0], m.end())
        else:
            chars.extend(v)
            offsets.extend([m.span()] * len(v))
    return "".join(chars), offsets


def resolve(hits, priority="longest"):
    if priority not in ("longest", "regex", "dictionary"):
        raise ValueError(priority)

    def rank(h):
        return (
            priority != "longest" and not h["source"].startswith(priority),
            h["start"] - h["end"],
            h["start"],
            h["label"],
        )

    chosen = []
    for h in sorted(hits, key=rank):
        if not any(h["start"] < p["end"] and p["start"] < h["end"] for p in chosen):
            chosen.append(h)
    return sorted(chosen, key=lambda x: x["start"])


class DictionaryDetector:
    supported = {"PERSON", "ADDRESS", "LOCATION", "PROFESSION"}

    def __init__(self, rows, normalized=False):
        self.normalized = normalized
        self.source = "dictionary_normalized" if normalized else "dictionary_exact"
        self.index = defaultdict(set)
        self.labels = defaultdict(set)
        for row in rows:
            if row["split"] != "train":
                raise ValueError("Training only")
            for e in row["entities"]:
                if e["label"] not in self.supported:
                    continue
                value = normalize(e["text"])[0] if normalized else e["text"]
                words = WORDS.findall(value)
                if words:
                    self.index[words[0]].add(len(words))
                    self.labels[value].add(e["label"])
        self.ambiguous = sum(len(x) > 1 for x in self.labels.values())

    def detect(self, text):
        s, offsets = normalize(text) if self.normalized else (text, None)
        words = list(WORDS.finditer(s))
        hits = []
        for i, m in enumerate(words):
            for n in self.index.get(m[0], ()):
                if i + n > len(words):
                    continue
                a, b = m.start(), words[i + n - 1].end()
                labels = self.labels.get(s[a:b], ())
                if len(labels) != 1:
                    continue
                if offsets:
                    a, b = offsets[a][0], offsets[b - 1][1]
                hits.append(
                    dict(
                        start=a,
                        end=b,
                        label=next(iter(labels)),
                        source=self.source,
                        text=text[a:b],
                    )
                )
        return resolve(hits)
