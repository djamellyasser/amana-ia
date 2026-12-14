"""Non-neural control. Build a lexicon of repeated left contexts from training only."""

import re
from collections import Counter, defaultdict

from src.detection.base import BaseDetector, check
from src.detection.dictionary_detector import resolve

BOUNDARY = re.compile(r"[\n|;؟?!،,]|\.(?=\s|$)")
GAP = re.compile(r"\s*(?::|=|—)?\s*$")


class CueDetector(BaseDetector):
    supported = {"PERSON", "LOCATION", "PROFESSION", "ADDRESS"}

    def __init__(self, rows):
        counts = defaultdict(Counter)
        for r in rows:
            if r["split"] != "train":
                raise ValueError("Training only")
            for e in r["entities"]:
                left = BOUNDARY.split(r["text"][: e["start"]])[-1]
                key = GAP.sub("", left).strip().casefold()
                if key and len(key.split()) <= 5:
                    counts[key][e["label"]] += 1
        self.entries = {}
        for k, h in counts.items():
            label, n = h.most_common(1)[0]
            if label in self.supported and n >= 25 and n / h.total() >= 0.98:
                self.entries[k] = label
        self.pattern = re.compile(
            r"\s*("
            + "|".join(map(re.escape, sorted(self.entries, key=len, reverse=True)))
            + r")(?:\s*[:=—]\s*|\s+)(\S(?:.*\S)?)\s*$",
            re.I,
        )

    def detect(self, text):
        hits = []
        i = 0
        for j in [m.start() for m in BOUNDARY.finditer(text)] + [len(text)]:
            m = self.pattern.fullmatch(text, i, j)
            if m and m[1].casefold() in self.entries:
                value = m[2]
                label = self.entries[m[1].casefold()]
                if (
                    1 <= len(value.split()) <= 6
                    and (label != "PERSON" or len(value.split()) >= 2)
                    and (label == "ADDRESS" or not re.search(r"\d", value))
                ):
                    hits.append(
                        dict(
                            text=value,
                            label=label,
                            start=m.start(2),
                            end=m.end(2),
                            source="cue",
                        )
                    )
            i = j + 1
        return check(text, resolve(hits))
