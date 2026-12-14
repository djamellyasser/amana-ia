from collections import Counter

from .base import check


class Fusion:
    def __init__(self, priorities=None, thresholds=None):
        self.priorities = (
            priorities
            if priorities is not None
            else {
                "regex": 3,
                "gliner": 2,
                "xlmr": 2,
                "distil": 2,
                "dictionary_normalized": 1,
            }
        )
        self.thresholds = thresholds or {}
        self.conflicts = Counter()

    def merge(self, text, items):
        def rank(p):
            return (
                -self.priorities.get(p["source"], 0),
                p["start"] - p["end"],
                p["start"],
                p["label"],
                p["source"],
            )

        result = []
        for p in sorted(check(text, items), key=rank):
            s = p["source"]
            if s in self.thresholds and (
                p["confidence"] is None or p["confidence"] < self.thresholds[s]
            ):
                self.conflicts["threshold", s, p["label"], "", ""] += 1
                continue
            prior = next(
                (q for q in result if p["start"] < q["end"] and q["start"] < p["end"]),
                None,
            )
            if prior:
                same = (p["start"], p["end"]) == (prior["start"], prior["end"])
                reason = (
                    "duplicate"
                    if same and p["label"] == prior["label"]
                    else "type"
                    if same
                    else "overlap"
                )
                self.conflicts[
                    reason, prior["source"], prior["label"], s, p["label"]
                ] += 1
            else:
                result.append(p)
        return sorted(result, key=lambda p: p["start"])
