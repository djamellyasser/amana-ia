import json
import re
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[2] / "configs/regex_patterns.json"


class RegexDetector:
    def __init__(self, config_path=None, *, mode=None):
        cfg = json.loads(Path(config_path or CONFIG).read_text("utf8"))
        self.mode = mode or cfg["mode"]
        if self.mode not in ("E1", "E2"):
            raise ValueError(self.mode)
        self.rules = []

        def add(label, value, prefix=""):
            self.rules.append(
                (
                    label,
                    re.compile(
                        r"(?<!\w)" + prefix + "(?P<value>" + value + r")(?!\w)", re.I
                    ),
                )
            )

        basic = cfg["generic"]
        if self.mode == "E2":
            formats = cfg["formats"]
            for label, cue in cfg["context"].items():
                key = "account" if label in ("RIB", "RIP") else label
                value = (
                    basic.get(label, formats.get(key, formats["money"]))
                    if label != "CCP"
                    else formats[label]
                )
                add(
                    label, value, "(?:" + cue + r")(?:\s+(?:ta3i|تاعي))?\s*[:=،,–-]?\s*"
                )
        for label, value in basic.items():
            if self.mode == "E1" or label in ("EMAIL", "PHONE"):
                add(label, value)
        self.supported = {label for label, _ in self.rules}

    def detect(self, text: str) -> list[dict]:
        hits = []
        for label, pattern in self.rules:
            for m in pattern.finditer(text):
                a, b = m.span("value")
                if any(a < h["end"] and b > h["start"] for h in hits):
                    continue
                hits.append(
                    dict(start=a, end=b, label=label, text=text[a:b], source="regex")
                )
        return sorted(hits, key=lambda e: e["start"])
