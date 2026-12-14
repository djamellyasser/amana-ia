import json
from collections import Counter
from hashlib import sha256

from .loader import LABELS, ROOT, SPLITS, records, save


def validate(row):
    errors = Counter()
    if (
        not isinstance(row, dict)
        or set(
            "id split language document_type template_id synthetic text entities".split()
        )
        - row.keys()
    ):
        return Counter(missing_fields=1)
    s = row["text"]
    if not isinstance(s, str) or not isinstance(row["entities"], list):
        return Counter(invalid_type=1)
    refs = {}
    counts = Counter()
    seen = set()
    end = 0
    for e in row["entities"]:
        if (
            not isinstance(e, dict)
            or set("start end text entity_id label".split()) - e.keys()
        ):
            errors["missing_fields"] += 1
            continue
        i, j, t, l = e["start"], e["end"], e["text"], e["label"]
        if not isinstance(t, str) or not isinstance(l, str):
            errors["invalid_type"] += 1
            continue
        if l not in LABELS:
            errors["unknown"] += 1
        if not t.strip():
            errors["empty"] += 1
        if t != t.strip():
            errors["whitespace"] += 1
        if type(i) != int or type(j) != int or not 0 <= i < j <= len(s):
            errors["offset"] += 1
        else:
            if s[i:j] != t:
                errors["unicode_slice_mismatch"] += 1
            if i < end:
                errors["overlap_or_order"] += 1
            end = max(j, end)
            if (i, j, l) in seen:
                errors["duplicate"] += 1
            seen.add((i, j, l))
        if (l, t) not in refs:
            counts[l] += 1
            refs[l, t] = f"{l}_{counts[l]}"
        if refs[l, t] != e["entity_id"]:
            errors["identifier"] += 1
    return errors


def audit():
    ids = set()
    rows = []
    stats = json.loads((ROOT / "stats.json").read_text("utf8"))
    for split in SPLITS:
        issues = Counter()
        n = 0
        for row in records(split, issues):
            n += 1
            issues.update(validate(row))
            if isinstance(row, dict):
                key = str(row.get("id"))
                if key in ids:
                    issues["duplicate_id"] += 1
                ids.add(key)
                if row.get("split") != split or row.get("synthetic") is not True:
                    issues["metadata"] += 1
        digest = sha256((ROOT / "data" / f"{split}.jsonl").read_bytes()).hexdigest()
        rows.append(
            dict(
                split=split,
                parsed=n,
                hash_matches=digest == stats[split]["sha256"],
                violations=sum(issues.values()),
                **issues,
            )
        )
    return save("quality", "validation", rows)
