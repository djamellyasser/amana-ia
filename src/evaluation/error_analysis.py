from collections import Counter


def errors(missed, extra):
    remaining = list(extra.elements())
    for a, b, l in missed.elements():
        candidates = [p for p in remaining if p[0] < b and a < p[1]]
        if not candidates:
            yield "missed entity", l, "none"
            continue

        def rank(p, a=a, b=b, l=l):
            i, j, t = p
            return (i == a and j == b, min(j, b) - max(i, a), t == l)

        p = max(candidates, key=rank)
        remaining.remove(p)
        i, j, t = p
        category = (
            "incorrect entity type"
            if t != l
            else "partial detection"
            if a <= i and j <= b
            else "incorrect boundary"
        )
        yield category, l, t
    for _, _, t in remaining:
        yield "false positive", "none", t


def diagnostics(text, missed, predicted, language):
    # Non-exclusive review signals, never treated as established causes.
    flags = Counter()
    for a, b, l in missed.elements():
        v = text[a:b]
        if any(c.isdigit() for c in v) and any(c in " ./-," for c in v):
            flags["formatting issue", language, l] += 1
        if any(i < b and a < j and t != l for i, j, t in predicted):
            flags["context ambiguity", language, l] += 1
    return flags
