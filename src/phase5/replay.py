"""Small, fictional application fixtures; research replay data is separate."""

import json
import re
from pathlib import Path

from src.detection.entity_fusion import Fusion
from src.detection.regex_detector import RegexDetector

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/fixtures/fictional_transfer.json"


class LocalDetector:
    """Portable E2 rules plus optional frozen neural proposals."""

    def __init__(self):
        self.base = RegexDetector(mode="E2")
        self.adapter = None
        self.review_queue = []

    def detect_from_candidates(self, text, candidates):
        return Fusion().merge(text, self._rules(text) + candidates)

    def _rules(self, text):
        proposals = self.base.detect(text)
        cues = {
            "PERSON": r"(?:name|nom|الاسم|اسمي)\s*[:：]\s*([^\n،,.]+)",
            "ADDRESS": r"(?:address|adresse|العنوان)\s*[:：]\s*([^\n،,.]+)",
        }
        for label, pattern in cues.items():
            for match in re.finditer(pattern, text, re.I):
                start, end = match.span(1)
                proposals.append(
                    dict(start=start, end=end, label=label, text=text[start:end], source="cue")
                )
        return proposals

    def detect(self, text):
        candidates = self.adapter.candidates(text) if self.adapter is not None else []
        return self.detect_from_candidates(text, candidates)


def detector():
    return LocalDetector()


def fixtures(cohort):
    if cohort not in ("demo", "challenge"):
        raise ValueError("Only the checked-in fictional demo fixture is available")
    row = json.loads(FIXTURE.read_text(encoding="utf-8"))
    if row.get("synthetic") is not True or row.get("prediction_source") != "fixture-cache":
        raise ValueError("Invalid fictional demo fixture")
    return [(row, row["predictions"])]
