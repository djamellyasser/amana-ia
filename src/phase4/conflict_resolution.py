import re

from .candidate_audit import FIN, SEM


def overlap(x, y):
    return x["start"] < y["end"] and y["start"] < x["end"]


def rank(t, x, policy):
    s = x["source"]
    l = x["label"]
    a = x["start"]
    b = x["end"]
    score = {
        "structured": 10,
        "financial": 9,
        "regex": 5,
        "gliner": 3,
        "dictionary_normalized": 2,
        "cue": 1,
    }.get(s, 0)
    if policy != "a":
        if s == "cue":
            score = 6
        if s == "dictionary_normalized" and l in ("ADDRESS", "PROFESSION", "LOCATION"):
            score = 4
        if policy == "c":
            if l in FIN and re.search(
                r"(?:da|dzd|دينار|دج|dinars?|سنتيم|centimes?)$", t[a:b], re.I
            ):
                score += 2
            if l in SEM and re.search(r"[:=—]\s*$", t[:a]):
                score += 2
            if l == "PERSON" and len(t[a:b].split()) < 2:
                score -= 2
    return -score, a - b, a, l, s, -(x.get("confidence") or 0)
