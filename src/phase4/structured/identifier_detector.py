"""Shape heuristics only. No official account checksums assumed."""

import re

from .age_detector import ages
from .context_validator import valid
from .date_detector import dates

NUM = re.compile(r"(?<!\w)\d(?:[. \u202f\xa0،-]?\d){8,}(?!\w)")


def formats(t):
    yield from dates(t)
    yield from ages(t)
    for m in NUM.finditer(t):
        n = sum(c.isdigit() for c in m[0])
        for l in {
            15: ["NIF"],
            16: ["CARD_NUMBER"],
            18: ["NIN"],
            20: ["RIP", "RIB"],
        }.get(n, []):
            yield *m.span(), l
    for m in re.finditer(
        r"(?<!\w)\d{6,12}\s*(?:cl[ée]|مفتاح|[-/]|\s)\s*\d{2}(?!\w)", t, re.I
    ):
        if not re.search(r"\d[ .-]$", t[: m.start()]) and not re.match(
            r"[ .-]\d", t[m.end() :]
        ):
            yield *m.span(), "CCP"
    for m in re.finditer(
        r"(?<!\w)(?:(?:\+|00)213[ .-]?(?:\(0\)[ .-]?)?|0)[567](?:[ .-]?\d){8}(?!\w|[ .-]\d)",
        t,
    ):
        if not re.search(r"\d[ .-]$", t[: m.start()]):
            yield *m.span(), "PHONE"


def detect(t, raw=False):
    hits = []
    for a, b, l in formats(t):
        if raw or l == "PHONE" or valid(t, a, b, l):
            hits.append(
                dict(
                    start=a,
                    end=b,
                    label=l,
                    text=t[a:b],
                    confidence=None,
                    source="structured",
                )
            )
    return hits
