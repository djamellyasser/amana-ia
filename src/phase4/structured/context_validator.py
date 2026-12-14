import json
import re
from pathlib import Path

cues = json.load(
    open(Path(__file__).resolve().parents[3] / "configs/regex_patterns.json")
)["context"]
cues.update(
    AGE=cues["AGE"] + "|3andi|âgé de",
    DATE_OF_BIRTH=cues["DATE_OF_BIRTH"] + "|ولدت|tweldit|تولدت|né le|née le|birth|dob",
    CARD_NUMBER=cues["CARD_NUMBER"] + "|card|بطاقة",
)


def valid(t, a, b, l):
    left = re.split(r"[;|\n؟!?]|\.(?=\s)", t[:a])[-1][-65:]
    right = t[b : b + 45]
    pattern = r"(?<!\w)(?:" + cues[l] + r")(?!\w)"
    if l == "AGE" and re.search("durée|مدة|délai|مهلة|crédit|prêt|القرض", left, re.I):
        return False
    return bool(
        re.search(pattern + r"[^\d;|]{0,22}$", left, re.I)
        or re.match(r"\s*(?:←|—|:)\s*" + pattern, right, re.I)
    )
