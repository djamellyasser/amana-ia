from .candidate_audit import LABELS, key
from .conflict_resolution import overlap, rank


def fuse(t, items, policy="a", thresholds=None, rejected=None):
    if policy not in ("a", "b", "c"):
        raise ValueError(policy)

    def reject(e, reason):
        if rejected is not None:
            rejected.append((e, reason))

    valid = []
    out = []
    for e in items:
        a = e["start"]
        b = e["end"]
        l = e["label"]
        if l not in LABELS:
            reject(e, "UNSUPPORTED_LABEL")
        elif not 0 <= a < b <= len(t) or t[a:b] != e.get("text", t[a:b]):
            reject(e, "INVALID_FORMAT")
        elif (
            e["source"] == "gliner"
            and not (thresholds or {}).get(l, 0.7) <= (e.get("confidence") or 0) <= 1
        ):
            reject(e, "LOW_CONFIDENCE")
        else:
            valid.append(e)
    for e in sorted(valid, key=lambda x: rank(t, x, policy)):
        prior = next((x for x in out if overlap(e, x)), None)
        if prior:
            reason = (
                "DUPLICATE"
                if key(prior) == key(e)
                else "CONFLICT"
                if key(prior)[:2] == key(e)[:2]
                else "OVERLAP"
            )
            reject(e, reason)
        else:
            out.append(e)
    return sorted(out, key=lambda x: x["start"])
