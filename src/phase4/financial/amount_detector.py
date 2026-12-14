import re

from .amount_normalizer import normalize
from .currency_patterns import PATTERN


def detect(text):
    hits = []
    for m in PATTERN.finditer(text):
        if (
            re.search(
                r"\d[./-]$|(?:réf|code|tél|ccp|rib|nin|carte|رقم)\s*[:=]?\s*$",
                text[: m.start()],
                re.I,
            )
            or len(re.findall(r"\d", m[0])) >= 14
        ):
            continue
        value, unit = normalize(m[0])
        hits.append(
            dict(
                start=m.start(),
                end=m.end(),
                text=m[0],
                label="MONEY",
                value=value,
                unit=unit,
                source="money",
                confidence=None,
            )
        )
    return hits
