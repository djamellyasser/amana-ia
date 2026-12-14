import random
import re
import unicodedata
from collections import Counter, defaultdict
from hashlib import sha256

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .loader import LABELS, SPLITS, records, save


def normalize(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def template(row):
    s = row["text"]
    for e in reversed(row["entities"]):
        s = s[: e["start"]] + "[" + e["label"] + "]" + s[e["end"] :]
    return normalize(s)


def nearest(train, dev):
    # Bound peak memory to 20 query rows per sparse multiplication.
    queries = random.Random(42).sample(dev, min(500, len(dev)))
    vector = TfidfVectorizer(analyzer="char", ngram_range=(3, 3), dtype=np.float32)
    index = vector.fit_transform(train).T.tocsr()
    scores = []
    for i in range(0, len(queries), 20):
        sim = vector.transform(queries[i : i + 20]) @ index
        scores.extend(sim.max(axis=1).toarray().ravel())
    return dict(
        sample=len(scores),
        mean=np.mean(scores),
        median=np.median(scores),
        p95=np.percentile(scores, 95),
        maximum=max(scores),
        at_least_090=sum(x >= 0.90 for x in scores),
    )


def quality():
    values = defaultdict(Counter)
    views = defaultdict(list)
    cues = defaultdict(Counter)
    dev_cues = []
    bias = []
    formats = []
    for split in SPLITS:
        b = Counter()
        shapes = defaultdict(Counter)
        for r in records(split):
            s = r["text"]
            es = r["entities"]
            prefix = "positive" if es else "negative"
            b[prefix] += 1
            b[prefix + "_reference"] += bool(re.search(r"(?<!\d)\d{8}(?!\d)", s))
            b[prefix + "_two_questions"] += s.count("?") == 2
            b["outside_loan"] += r["document_type"] != "loan" and any(
                e["label"] == "LOAN_AMOUNT" for e in es
            )
            b["mixed_greeting"] += s.startswith("Bonjour عليكم")
            views["exact", split].append(s)
            views["normalized", split].append(normalize(s))
            views["template", split].append(template(r))
            views["structure", split].append(
                " ".join(e["label"] for e in es) or "negative"
            )
            views["intent_id", split].append(r["template_id"])
            for e in es:
                l, v = e["label"], e["text"]
                values[split, l][v] += 1
                cue = re.findall(r"\w+", s[: e["start"]].casefold())[-1:]
                cue = tuple(cue)
                if split == "train":
                    cues[cue][l] += 1
                else:
                    dev_cues.append((cue, l))
                if l in (
                    "PHONE",
                    "CCP",
                    "NIN",
                    "NIF",
                    "RIB",
                    "RIP",
                    "CARD_NUMBER",
                    "EMAIL",
                    "BALANCE",
                    "SALARY",
                    "LOAN_AMOUNT",
                    "TRANSACTION_AMOUNT",
                ):
                    shapes[l][re.sub(r"\d", "D", v)] += 1
                    b[l + "_zero"] += v.startswith("0")
                    if l == "EMAIL":
                        b["example_domain"] += v.endswith("@example.org")
                    if l in ("LOAN_AMOUNT", "SALARY", "TRANSACTION_AMOUNT"):
                        b[l + "_multiple100"] += int(re.sub(r"\D", "", v)) % 100 == 0
        bias.append(dict(split=split, **b))
        for l, h in shapes.items():
            formats.append(
                dict(
                    split=split,
                    label=l,
                    shapes=len(h),
                    most_common_count=max(h.values()),
                    total=h.total(),
                )
            )
    leak = []
    for l in LABELS:
        a, b = [values[k, l] for k in SPLITS]
        seen = sum(n for v, n in b.items() if v in a)
        leak.append(
            dict(
                label=l,
                train_unique=len(a),
                dev_unique=len(b),
                train_repeats=a.total() - len(a),
                dev_repeats=b.total() - len(b),
                dev_mentions=b.total(),
                shared=len(a.keys() & b.keys()),
                seen_pct=100 * seen / b.total(),
                unseen_pct=100 * (b.total() - seen) / b.total(),
                jaccard=len(a.keys() & b.keys()) / len(a.keys() | b.keys()),
            )
        )
    duplicates = []
    frequency = []
    similar = []
    for key in ["exact", "normalized", "template", "structure", "intent_id"]:
        x, y = [views[key, k] for k in SPLITS]
        a, b = Counter(x), Counter(y)
        duplicates.append(
            dict(
                view=key,
                train_unique=len(a),
                dev_unique=len(b),
                train_extra=len(x) - len(a),
                dev_extra=len(y) - len(b),
                shared=len(a.keys() & b.keys()),
                dev_seen=sum(n for v, n in b.items() if v in a),
                train_diversity=len(a) / len(x),
                dev_diversity=len(b) / len(y),
            )
        )
        if key in ("template", "structure"):
            frequency.extend(
                dict(
                    view=key,
                    digest=sha256(v.encode()).hexdigest(),
                    train=a[v],
                    dev=b[v],
                )
                for v in dict.fromkeys(x + y)
            )
        if key in ("normalized", "template"):
            similar.append(dict(view=key, **nearest(x, y)))
    correct = sum(
        bool(cues.get(c)) and cues[c].most_common(1)[0][0] == l for c, l in dev_cues
    )
    probe = [
        dict(
            train_contexts=len(cues),
            dev_mentions=len(dev_cues),
            covered=sum(c in cues for c, l in dev_cues),
            correct=correct,
            accuracy=correct / len(dev_cues),
        )
    ]
    return {
        k: save("quality", k, v)
        for k, v in dict(
            leakage=leak,
            duplicates=duplicates,
            near=similar,
            context=probe,
            artifacts=bias,
            formats=formats,
            frequencies=frequency,
        ).items()
    }
