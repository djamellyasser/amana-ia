import re


def ages(t):
    for m in re.finditer(
        r"(?<!\w)(\d{1,3})\s*(?:ans?|years?|سنة|سنه|عام|3am)(?!\w)", t, re.I
    ):
        if int(m[1]) <= 120:
            yield *m.span(), "AGE"
