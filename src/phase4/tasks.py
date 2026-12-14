"""Task-level diagnostics with independent span, role and format denominators."""

import json
import re
import time
from collections import Counter, defaultdict

import joblib
import pandas as pd
from sklearn.metrics import classification_report

from src.v2.common import load

from .candidate_audit import FIN, STRUCT, R, subset
from .conflict_resolution import overlap
from .financial.amount_detector import detect
from .financial.currency_patterns import UNIT
from .financial.role_classifier import M, context, examples, fit, rule
from .structured.identifier_detector import detect as identifiers
from .threshold_calibration import rates


def windows(k):
    row = (
        pd.read_csv(R / "role_search.csv")
        .query("model==@k")
        .sort_values("f1", ascending=False)
        .iloc[0]
    )
    return 0 if row.window == "sentence" else int(row.window)


def data(rows, oracle, w):
    items = list(examples(rows, oracle))
    return (
        [context(t, h, i, w) for t, h, i, y, l in items],
        [a[3] for a in items],
        [a[4] for a in items],
    )


def main():
    money = []
    struct = []
    roles = []
    conf = []
    runtime = []
    groups = {s: subset(s) for s in ("calibration", "reporting", "challenge")}
    for s, rows in groups.items():
        stats = defaultdict(Counter)
        for r in rows:
            t = r["text"]
            g = [e for e in r["entities"] if e["label"] in FIN]
            p = detect(t)
            for lang in ["all", r["language"]]:
                c = stats[lang]
                c["gold"] += len(g)
                c["predicted"] += len(p)
                for e in g:
                    ov = [x for x in p if overlap(e, x)]
                    c["partial"] += bool(ov)
                    c["tp"] += any(
                        (x["start"], x["end"]) == (e["start"], e["end"]) for x in ov
                    )
                    u = re.search(UNIT, e["text"], re.I)
                    if u and ov:
                        c["unit_n"] += 1
                        c["unit_ok"] += any(
                            x["start"] <= e["start"] + u.start()
                            and x["end"] >= e["start"] + u.end()
                            for x in ov
                        )
        for lang, c in stats.items():
            a = c.pop("tp")
            money.append(
                dict(
                    dataset=s,
                    language=lang,
                    **c,
                    **rates(a, c["predicted"] - a, c["gold"] - a),
                    overlap_recall=c["partial"] / c["gold"],
                    currency_inclusion=c["unit_ok"] / c["unit_n"]
                    if c["unit_n"]
                    else None,
                    normalization_accuracy=None,
                )
            )
        for raw in (True, False):
            counts = defaultdict(Counter)
            for r in rows:
                p = identifiers(r["text"], raw)
                for l in sorted(STRUCT - {"EMAIL"}):
                    spans = lambda items: {
                        (e["start"], e["end"]) for e in items if e["label"] == l
                    }
                    a, b = spans(r["entities"]), spans(p)
                    counts[l].update(tp=len(a & b), fp=len(b - a), fn=len(a - b))
            for l, c in counts.items():
                struct.append(
                    dict(
                        dataset=s,
                        label=l,
                        stage="format" if raw else "context",
                        **rates(**c),
                        checksum=None,
                    )
                )
    for k in ["E14a", "E14b", "E14c"]:
        w = windows(k)
        x, y, _ = data(load("V2", "train"), True, w)
        seen = set(x)
        model = None
        if k != "E14a":
            if k[-1] == json.load(open(M / "model_metadata.json"))["model"]:
                model = joblib.load(M / "financial_role_pipeline.joblib")
            else:
                model = fit(x, y, k[-1])
        for s, rows in groups.items():
            for oracle in [True, False]:
                z, g, langs = data(rows, oracle, w)
                tag = dict(dataset=s, model=k, task="oracle" if oracle else "predicted")
                start = time.perf_counter()
                pred = list(map(rule, z)) if model is None else model.predict(z)
                runtime.append(
                    dict(
                        **tag,
                        ms_per_amount=1000 * (time.perf_counter() - start) / len(z),
                        n=len(z),
                        bytes=len(__import__("pickle").dumps(model)) if model else None,
                    )
                )
                for (a, b), v in Counter(zip(g, pred)).items():
                    conf.append(dict(**tag, gold=a, predicted=b, count=v))
                for lang in ["all", "unseen_context", *sorted(set(langs))]:
                    sub = [
                        (a, b)
                        for a, b, l, t in zip(g, pred, langs, z)
                        if lang == "all"
                        or lang == l
                        or (lang == "unseen_context" and t not in seen)
                    ]
                    if not sub:
                        continue
                    report = classification_report(
                        *zip(*sub), output_dict=True, zero_division=float("nan")
                    )
                    for l, d in report.items():
                        if isinstance(d, dict):
                            roles.append(
                                dict(
                                    **tag,
                                    language=lang,
                                    label=l,
                                    accuracy=report.get("accuracy"),
                                    **d,
                                )
                            )
                if not oracle:
                    tp = sum(a == b and b in FIN for a, b in zip(g, pred))
                    fp = sum(b in FIN for b in pred) - tp
                    roles.append(
                        dict(
                            **{**tag, "task": "end_to_end"},
                            language="all",
                            label="micro",
                            **rates(
                                tp,
                                fp,
                                sum(
                                    e["label"] in FIN
                                    for r in rows
                                    for e in r["entities"]
                                )
                                - tp,
                            ),
                        )
                    )
    for name, items in [
        ("money", money),
        ("format", struct),
        ("role", roles),
        ("confusion", conf),
        ("role_runtime", runtime),
    ]:
        pd.DataFrame(items).to_csv(R / (name + "_metrics.csv"), index=False)


if __name__ == "__main__":
    main()
