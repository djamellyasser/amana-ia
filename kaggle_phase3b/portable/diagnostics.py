import re
import unicodedata
from collections import Counter, defaultdict
from decimal import Decimal

from src.data.loader import LABELS
from src.evaluation.metrics import evaluate
from src.phase3.data import contexts
from src.v2.benchmark import stratify

MONEY = {"SALARY", "LOAN_AMOUNT", "BALANCE", "TRANSACTION_AMOUNT"}
FOCUS = MONEY | {"CARD_NUMBER", "DATE_OF_BIRTH"}
SEM = {"PERSON", "LOCATION", "PROFESSION", "ADDRESS"}
CURRENCY = re.compile(
    r"(?<![a-z])(?:DZD|DA|dinars?|دج|دينار(?: جزائري)?|دنانير|centimes?|سنتيم)(?![a-z])",
    re.I,
)


def money(v):
    unit = CURRENCY.search(v)
    currency = (
        None
        if not unit
        else ("centime" if re.search("cent|سنتيم", unit[0], re.I) else "dinar")
    )
    s = (
        "".join(str(unicodedata.decimal(x)) if x.isdecimal() else x for x in v)
        .replace("٫", ".")
        .replace("٬", "")
    )
    m = re.search(r"\d(?:[\d\s]*\d)?(?:[.,]\d+)?", s)
    number = None
    if m:
        number = Decimal(re.sub(r"\s", "", m[0]).replace(",", "."))
        if re.search(r"ألف|mille", s, re.I):
            number *= 1000
    return number, currency


def financial(rows, preds, meta):
    counts = defaultdict(Counter)
    for row, ps, ctx in zip(rows, preds, meta, strict=True):
        gold = [
            (g, c)
            for g, c in zip(row["entities"], ctx, strict=True)
            if g["label"] in MONEY
        ]
        pred = [p for p in ps if p["label"] in MONEY]
        pairs = []
        for i, (g, _) in enumerate(gold):
            for j, p in enumerate(pred):
                overlap = min(g["end"], p["end"]) - max(g["start"], p["start"])
                if overlap > 0:
                    pairs.append(
                        (
                            (p["start"], p["end"]) == (g["start"], g["end"]),
                            overlap,
                            i,
                            j,
                        )
                    )
        used = set()
        chosen = {}
        for exact, _, i, j in sorted(pairs, reverse=True):
            if i not in chosen and j not in used:
                chosen[i] = (pred[j], exact)
                used.add(j)
        counts["all", "all"]["monetary_predictions"] += len(pred)
        for i, (g, c) in enumerate(gold):
            number, currency = money(g["text"])
            p, exact = chosen.get(i, (None, False))
            flags = Counter(gold=1, currency_gold=int(currency is not None))
            if p is None:
                flags["no_money_overlap"] = 1
                flags[
                    "complete_failure"
                    if not any(
                        x["end"] > g["start"] and x["start"] < g["end"] for x in ps
                    )
                    else "nonmoney_only"
                ] = 1
            else:
                value, unit = money(p["text"])
                correct = p["label"] == g["label"]
                flags.update(
                    dict(
                        overlap=1,
                        exact_boundary=int(exact),
                        strict_tp=int(exact and correct),
                        correct_role=int(correct),
                        incorrect_role=int(not correct),
                        wrong_boundary=int(not exact),
                        same_number_wrong_boundary=int(
                            not exact and number is not None and number == value
                        ),
                        currency_correct=int(currency is not None and unit == currency),
                        missing_currency=int(currency is not None and unit is None),
                        wrong_currency=int(
                            currency is not None
                            and unit is not None
                            and unit != currency
                        ),
                    )
                )
            fmt = "decimal" if re.search(r"\d[.,٫]\d", g["text"]) else "other"
            for key in [
                ("all", "all"),
                ("label", g["label"]),
                ("language", row["language"]),
                ("format", fmt),
                ("context_proxy", c["kind"]),
            ]:
                counts[key].update(flags)
    out = []
    for (dim, group), c in counts.items():
        for field in "overlap exact_boundary strict_tp correct_role incorrect_role wrong_boundary same_number_wrong_boundary currency_correct missing_currency wrong_currency no_money_overlap complete_failure nonmoney_only".split():
            c[field] += 0
        item = dict(dimension=dim, group=group, **c)
        for key, num, den in [
            ("strict_recall", "strict_tp", "gold"),
            ("span_recall", "exact_boundary", "gold"),
            ("overlap_recall", "overlap", "gold"),
            ("role_accuracy_on_overlap", "correct_role", "overlap"),
            ("currency_recall", "currency_correct", "currency_gold"),
        ]:
            item[key] = c[num] / c[den] if c[den] else None
        if dim == "all":
            item["span_precision"] = (
                c["exact_boundary"] / c["monetary_predictions"]
                if c["monetary_predictions"]
                else None
            )
        out.append(item)
    return out


class Replay:
    def __init__(self, pred):
        self.pred = iter(pred)

    def detect(self, text):
        return next(self.pred)


def analyze(name, rows, preds, supported, values):
    common = (
        {"PERSON", "LOCATION"}
        if {"PERSON", "LOCATION"} <= supported
        else {"PHONE", "EMAIL"}
        if {"PHONE", "EMAIL"} <= supported
        else None
    )
    result = evaluate(Replay(preds), rows, name, supported, common)
    del result["latency_metrics"]
    for key in ["per_language_metrics", "per_document_metrics", "overall_metrics"]:
        for row in result[key]:
            labels = {"all": LABELS, "supported": supported, "common": common}[
                row["scope"]
            ]
            row.update(
                labels=" ".join(sorted(labels)),
                gold=row["tp"] + row["fn"],
                predicted=row["tp"] + row["fp"],
            )
            if row["scope"] == "common":
                row["scope"] = "+".join(sorted(common))
            if key == "overall_metrics":
                n = sum(any(e["label"] in labels for e in r["entities"]) for r in rows)
                row.update(
                    positive_docs=n,
                    missed_rate=row["documents_with_fn"] / n if n else None,
                )
    for row in result["per_entity_metrics"]:
        row.update(gold=row["tp"] + row["fn"], predicted=row["tp"] + row["fp"])
    meta = contexts(rows)
    result["financial_metrics"] = financial(rows, preds, meta)
    result["generalization_metrics"] = stratify(
        rows, preds, meta, values, supported, "phase3b"
    )
    return result
