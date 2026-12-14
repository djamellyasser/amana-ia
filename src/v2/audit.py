import re
from collections import Counter, defaultdict
from datetime import date, datetime

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

from src.data.loader import LABELS, save
from src.data.quality import nearest, normalize, template

from .common import load, validate
from .finance import age


def check_age(es, version="V2"):
    vals = {e["label"]: e["text"] for e in es}
    if "AGE" in vals and "DATE_OF_BIRTH" in vals:
        s = vals["DATE_OF_BIRTH"]
        d = datetime.strptime(
            s, "%Y-%m-%d" if "-" in s else "%d/%m/%Y" if "/" in s else "%d.%m.%Y"
        ).date()
        ref = date(2026, 12, 14)
        expected = (
            age(d)
            if version == "V2"
            else ref.year - d.year - ((ref.month, ref.day) < (d.month, d.day))
        )
        return int(vals["AGE"].split()[0]) == expected
    return True


def audit(version):
    counts = defaultdict(Counter)
    surfaces = defaultdict(Counter)
    views = defaultdict(list)
    ctx = defaultdict(Counter)
    features = defaultdict(list)
    neg = defaultdict(list)
    seen_ids = set()
    train_cues = set()
    train_families = set()
    shapes = defaultdict(Counter)
    for split in ["train", "dev"]:
        c = counts[split]
        meta = load(version, split, True) if version == "V2" else None
        for row in load(version, split):
            text = row["text"]
            es = row["entities"]
            c["issues"] += sum(validate(row).values()) + int(
                row["id"] in seen_ids
                or row["split"] != split
                or not check_age(es, version)
            )
            seen_ids.add(row["id"])
            c["documents"] += 1
            c["mentions"] += len(es)
            c[row["language"]] += 1
            c[row["document_type"]] += 1
            c["negatives"] += not es
            c["two_questions_negative" if not es else "two_questions_positive"] += (
                text.count("?") + text.count("؟") == 2
            )
            c["repeated"] += len({(e["label"], e["text"]) for e in es}) < len(es)
            c["multi_person"] += (
                len({e["text"] for e in es if e["label"] == "PERSON"}) > 1
            )
            c["loan_outside"] += row["document_type"] != "loan" and any(
                e["label"] == "LOAN_AMOUNT" for e in es
            )
            if meta:
                m = next(meta)
                assert m["id"] == row["id"] and len(m["contexts"]) == len(es)
            views[split, "exact"].append(text)
            views[split, "normalized"].append(normalize(text))
            views[split, "template"].append(template(row))
            views[split, "sequence"].append(" ".join(e["label"] for e in es))
            features[split].append(
                [
                    len(text),
                    text.count("?") + text.count("؟"),
                    *[text.count(p) for p in ".:;=,،—\n|/+-"],
                    sum(x.isdecimal() for x in text),
                ]
            )
            neg[split].append(int(not es))
            for j, e in enumerate(es):
                l, v = e["label"], e["text"]
                surfaces[split, l][v] += 1
                cue = tuple(re.findall(r"\w+", text[: e["start"]].casefold())[-1:])
                if split == "train":
                    ctx[cue][l] += 1
                elif cue in ctx:
                    c["correct"] += ctx[cue].most_common(1)[0][0] == l
                if meta:
                    a = m["contexts"][j]
                    roots = set((a["family"] or "").split("/")) - {""}
                    if split == "train":
                        train_cues.add(a["cue"])
                        train_families.update(roots)
                    else:
                        assert (a["cue"] in train_cues) == (
                            m["cue_partition"] == "train"
                        )
                        if roots:
                            familiar = m["lexical_partition"] == "train"
                            assert (v in surfaces["train", l]) == familiar
                            assert (
                                roots <= train_families
                                if familiar
                                else roots.isdisjoint(train_families)
                            )
                if l in (
                    "NIF",
                    "NIN",
                    "CARD_NUMBER",
                    "RIB",
                    "RIP",
                    "PHONE",
                    "CCP",
                    "EMAIL",
                    "SALARY",
                    "TRANSACTION_AMOUNT",
                    "LOAN_AMOUNT",
                    "BALANCE",
                ):
                    shapes[split, l][re.sub(r"\d", "D", v)] += 1
                    c[l + "_zero"] += v.startswith("0")
                    if l == "SALARY":
                        c["salary_decimal"] += bool(re.search(r"[.,]\d\d\s", v))
        if meta:
            assert next(meta, None) is None
    tables = {}
    tables["counts"] = [dict(split=s, **c) for s, c in counts.items()]
    tables["formats"] = [
        dict(
            split=s,
            label=l,
            shapes=len(x),
            mentions=x.total(),
            leading_zero=counts[s][l + "_zero"],
        )
        for (s, l), x in shapes.items()
    ]
    tables["overlap"] = []
    for l in LABELS:
        a, b = surfaces["train", l], surfaces["dev", l]
        u = sum(n for v, n in b.items() if v not in a)
        tables["overlap"].append(
            dict(
                label=l,
                train_unique=len(a),
                dev_unique=len(b),
                shared=len(a.keys() & b.keys()),
                jaccard=len(a.keys() & b.keys()) / len(a.keys() | b.keys()),
                dev=b.total(),
                unseen=u,
                unseen_ratio=u / b.total(),
                train_diversity=len(a) / a.total(),
            )
        )
    tables["duplicates"] = []
    for k in ["exact", "normalized", "template", "sequence"]:
        x, y = [views[s, k] for s in ("train", "dev")]
        a, b = set(x), set(y)
        tables["duplicates"].append(
            dict(
                view=k,
                train_unique=len(a),
                dev_unique=len(b),
                shared=len(a & b),
                dev_seen=sum(t in a for t in y),
                train_extra=len(x) - len(a),
                dev_extra=len(y) - len(b),
            )
        )
    tables["nearest"] = [
        dict(view=k, **nearest(views["train", k], views["dev", k]))
        for k in ["normalized", "template"]
    ]
    tables["artifacts"] = []
    for name, cols in [
        ("length", [0]),
        ("questions", [1]),
        ("punctuation", slice(1, -1)),
        ("combined", slice(None)),
    ]:
        clf = RandomForestClassifier(
            n_estimators=50, max_depth=8, min_samples_leaf=10, random_state=42, n_jobs=2
        )
        clf.fit(np.array(features["train"])[:, cols], neg["train"])
        pred = clf.predict_proba(np.array(features["dev"])[:, cols])[:, 1]
        tables["artifacts"].append(
            dict(
                features=name,
                auc=roc_auc_score(neg["dev"], pred),
                n=len(pred),
                negative=sum(neg["dev"]),
            )
        )
    for key, rows in tables.items():
        save("v2/quality", version + "_" + key, rows)
    d = counts["dev"]
    out = {
        l: len(surfaces["train", l])
        for l in ["PERSON", "LOCATION", "PROFESSION", "ADDRESS"]
    }
    out.update(
        typed_diversity=sum(x["train_unique"] for x in tables["overlap"])
        / counts["train"]["mentions"],
        unseen=sum(x["unseen"] for x in tables["overlap"]) / d["mentions"],
        person_unseen=tables["overlap"][LABELS.index("PERSON")]["unseen_ratio"],
        template_diversity=tables["duplicates"][2]["train_unique"]
        / counts["train"]["documents"],
        cue_accuracy=d["correct"] / d["mentions"],
        negative_share=d["negatives"] / d["documents"],
        duplicate_excess=sum(map(len, [views["train", "exact"], views["dev", "exact"]]))
        - len(set(views["train", "exact"] + views["dev", "exact"])),
        near_rate=tables["nearest"][0]["at_least_090"] / tables["nearest"][0]["sample"],
        mean_id_shapes=np.mean(
            [
                len(shapes["train", l])
                for l in ["NIF", "NIN", "RIB", "RIP", "CARD_NUMBER"]
            ]
        ),
        email_shapes=len(shapes["train", "EMAIL"]),
        salary_decimal=d["salary_decimal"] / surfaces["dev", "SALARY"].total(),
        loan_outside=d["loan_outside"],
        language_share_min=min(d[k] for k in ["fr", "dz", "ar", "arabizi", "mixed"])
        / d["documents"],
        issues=sum(x["issues"] for x in counts.values()),
    )
    out.update({x["features"] + "_auc": x["auc"] for x in tables["artifacts"]})
    return out


def compare():
    a, b = map(audit, ["V1", "V2"])
    return save(
        "v2/quality",
        "comparison",
        [dict(metric=k, V1=v, V2=b[k], change=b[k] - v) for k, v in a.items()],
    )


if __name__ == "__main__":
    print(compare())
