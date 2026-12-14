import json
import re
import time
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from src.phase4.candidate_audit import FIN, R, pd, subset
from src.v2.common import load

from .amount_detector import detect
from .context_extractor import context

M = Path("models/phase4")
patterns = {
    "SALARY": "salaire|gagne|touche|revenu|راتب|نخلص|أتقاضى|chhar|شهر|nkhales",
    "BALANCE": "solde|reste|رصيد|بقالي|تبقى|b9ali",
    "LOAN_AMOUNT": "crédit|prêt|emprunt|nselef|اقتراض|نسلف|قرض|كريدي",
    "TRANSACTION_AMOUNT": "virement|transf|opération|en jeu|عملية|تحويل|حولت",
}


def rule(x):
    left, right = x.lower().split(" <money> ", 1)
    hits = [
        (m.start(), l)
        for l, p in patterns.items()
        for m in re.finditer(p, left.split("<other_money>")[-1])
    ]
    return (
        max(hits)[1] if hits else ("SALARY" if re.match("par mois", right) else "OTHER")
    )


def fit(x, y, kind):
    feats = FeatureUnion(
        [
            (
                a,
                TfidfVectorizer(
                    analyzer=a,
                    ngram_range=g,
                    min_df=3,
                    sublinear_tf=True,
                    dtype=__import__("numpy").float64,
                ),
            )
            for a, g in [("word", (1, 2)), ("char", (3, 5))]
        ]
    )
    clf = LogisticRegression if kind == "b" else LinearSVC
    return Pipeline(
        [
            ("features", feats),
            ("clf", clf(class_weight="balanced", random_state=42, max_iter=1000)),
        ]
    ).fit(x, y)


def examples(rows, oracle=False):
    for r in rows:
        t = r["text"]
        g = [e for e in r["entities"] if e["label"] in FIN]
        items = g if oracle else detect(t)
        for i, e in enumerate(items):
            y = next(
                (
                    a["label"]
                    for a in g
                    if (a["start"], a["end"]) == (e["start"], e["end"])
                ),
                "OTHER",
            )
            yield t, items, i, y, r["language"]


def train():
    tr = []
    extra = 0
    for r in load("V2", "train"):
        assert r["split"] == "train"
        gold = list(examples([r], True))
        tr.extend(gold)
        for a in examples([r]):
            if a[3] != "OTHER" and len(a[1]) != len(gold) or not r["entities"]:
                tr.append(a)
                extra += 1
    rows = subset("calibration")
    cal = list(examples(rows))
    total = sum(e["label"] in FIN for r in rows for e in r["entities"])
    scores = []
    best = -1
    bestml = -1
    by_model = {}
    for w in [5, 10, 20, 0]:

        def xy(data):
            return [context(t, h, i, w) for t, h, i, y, l in data], [a[3] for a in data]

        x, y = xy(tr)
        z, g = xy(cal)
        for k in "abc":
            model = None if k == "a" else fit(x, y, k)
            start = time.perf_counter()
            p = list(map(rule, z)) if model is None else model.predict(z)
            ms = (time.perf_counter() - start) * 1000 / len(z)
            conditional = f1_score(g, p, labels=sorted(FIN), average="micro")
            score = (
                2
                * sum(a == b and a in FIN for a, b in zip(g, p))
                / (total + sum(b in FIN for b in p))
            )
            scores.append(
                dict(
                    model="E14" + k,
                    window=w or "sentence",
                    f1=score,
                    conditional_f1=conditional,
                    ms=ms,
                )
            )
            print(scores[-1], flush=True)
            if model is not None and score > by_model.get(k, -1):
                by_model[k] = score
                joblib.dump(model, M / f"E14{k}.joblib", compress=3)
            if model is not None and score > bestml:
                bestml = score
                joblib.dump(model, M / "financial_role_pipeline.joblib", compress=3)
                meta = dict(
                    model=k,
                    window=w,
                    examples=len(y),
                    extra=extra,
                    classes=list(map(str, model.classes_)),
                    seed=42,
                )
            if score > best:
                best = score
                winner = dict(model=k, window=w)
    pd.DataFrame(scores).to_csv(R / "role_search.csv", index=False)
    import hashlib

    meta["sha256"] = hashlib.sha256(
        (M / "financial_role_pipeline.joblib").read_bytes()
    ).hexdigest()
    meta["bytes"] = (M / "financial_role_pipeline.joblib").stat().st_size
    (M / "model_metadata.json").write_text(json.dumps(meta, indent=2))
    Path("configs/phase4/financial_config.json").write_text(json.dumps(winner))


if __name__ == "__main__":
    train()
