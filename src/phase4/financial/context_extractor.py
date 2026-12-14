import re


def context(text, items, i, w):
    a = items[i]["start"]
    b = items[i]["end"]
    for e in reversed(items[i + 1 :]):
        text = text[: e["start"]] + " <OTHER_MONEY> " + text[e["end"] :]
    left = text[:a]
    right = text[b:]
    for e in reversed(items[:i]):
        left = left[: e["start"]] + " <OTHER_MONEY> " + left[e["end"] :]
    if w:
        left = " ".join(left.split()[-w:])
        right = " ".join(right.split()[:w])
    else:
        sep = r"[!?؟;|\n]|\.(?=\s)"
        left = re.split(sep, left)[-1]
        right = re.split(sep, right)[0]
    return left + " <MONEY> " + right
