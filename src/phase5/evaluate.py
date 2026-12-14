"""Offline development diagnostics. Only counts leave the review process."""

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from .replay import detector, fixtures
from .review import FIN, POLICIES, Review, Span, masks

CARD = re.compile(r"(?<!\d)\d{4}(?:[ \u202f]{2,}\d{4}){3}(?!\d)")
COMPLAINT = re.compile(
    r"réclamation|plainte|conteste|deux fois|double|prélèvement|débit|erreur|شكوى|اعتراض|مرتين|زوج مرات|خصم|غلط|zouj fois|marrat",
    re.I,
)


def simulate(r):
    """Scripted review only. Use visible shape, never gold offsets."""
    for m in CARD.finditer(r.text):
        if all(s.end <= m.start() or s.start >= m.end() for s in r.spans):
            r.add(Span(*m.span(), "CARD_NUMBER"))


def exposure(gold, masked):
    c = Counter(
        required=0, partial=0, untouched=0, covered=0, required_chars=0, visible_chars=0
    )
    for g in gold:
        n = g.end - g.start
        hidden = sum(max(0, min(g.end, s.end) - max(g.start, s.start)) for s in masked)
        c["required"] += 1
        c["required_chars"] += n
        c["visible_chars"] += n - hidden
        c["covered" if hidden == n else "untouched" if not hidden else "partial"] += 1
    return c


def fields(d, t):
    """Lightweight, descriptive money cue summary for the UI; not a benchmark."""
    import re

    from src.phase4.financial.amount_detector import detect

    items = detect(t)
    result = Counter()
    cues = {
        "SALARY": r"salaire|revenu|راتب|نخلص|أتقاضى",
        "BALANCE": r"solde|رصيد|بقالي|تبقى",
        "LOAN_AMOUNT": r"crédit|prêt|قرض|كريدي",
        "TRANSACTION_AMOUNT": r"virement|transfert|opération|تحويل|عملية",
    }
    for item in items:
        left = t[max(0, item["start"] - 80) : item["start"]]
        matches = [label for label, pattern in cues.items() if re.search(pattern, left, re.I)]
        result[(matches[-1] if matches else "OTHER", item["text"])] += 1
    return result


def utility(d, t, row):
    complaint = bool(COMPLAINT.search(t))
    actual = row["document_type"] == "complaint"
    gold = Counter(
        (e["label"], e["text"]) for e in row["entities"] if e["label"] in FIN
    )
    found = fields(d, t)
    return Counter(
        documents=1,
        complaint_gold=int(actual),
        complaint_predicted=int(complaint),
        complaint_tp=int(actual and complaint),
        complaint_correct=int(actual == complaint),
        financial_gold=gold.total(),
        financial_predicted=found.total(),
        financial_tp=(found & gold).total(),
    )


def main():
    d = detector()
    output = []
    detail = []
    coverage = []
    for cohort in ["demo"]:
        totals = defaultdict(Counter)
        by_label = defaultdict(Counter)
        mix = Counter()
        for row, neural in fixtures(cohort):
            t = row["text"]
            pred = d.detect_from_candidates(t, neural)
            gold = Review(t, row["entities"]).ordered()
            mix.update(
                documents=1,
                cards=sum(e.label == "CARD_NUMBER" for e in gold),
                addresses=sum(e.label == "ADDRESS" for e in gold),
                rtl=bool(re.search("[ء-ي]", t)),
                multiple_amounts=sum(e.label in FIN for e in gold) > 1,
                repeated_names=any(
                    v > 1
                    for v in Counter(
                        t[e.start : e.end] for e in gold if e.label == "PERSON"
                    ).values()
                ),
            )
            original = utility(d, t, row)
            memo = {t: original}
            for stage in ["gold", "predicted", "simulated"]:
                r = Review(t, row["entities"] if stage == "gold" else pred)
                if stage == "simulated":
                    simulate(r)
                for policy in POLICIES:
                    r.set_policy(policy)
                    # Evaluation has no export permission.
                    protected = r.preview()
                    masked = [s for s in r.ordered() if masks(t, s, policy)]
                    required = [
                        s for s in gold if policy != "financial" or s.label not in FIN
                    ]
                    x = exposure(required, masked)
                    if protected not in memo:
                        memo[protected] = utility(d, protected, row)
                    summary = totals[stage, policy]
                    summary.update(x)
                    summary.update(
                        leaking_docs=int(x["visible_chars"] > 0),
                        docs_requiring_mask=int(bool(required)),
                        added=len(r.spans) - len(pred) if stage == "simulated" else 0,
                    )
                    for prefix, data in [
                        ("before", original),
                        ("after", memo[protected]),
                    ]:
                        summary.update({prefix + "_" + k: v for k, v in data.items()})
                    for g in required:
                        by_label[stage, policy, g.label].update(exposure([g], masked))
        coverage.append(dict(cohort=cohort, **mix))
        for (stage, policy), v in totals.items():
            assert v["required"] == v["untouched"] + v["covered"] + v["partial"]
            if stage == "gold":
                assert not v["visible_chars"]
            output.append(dict(cohort=cohort, stage=stage, policy=policy, **v))
        for (stage, policy, label), v in by_label.items():
            detail.append(
                dict(cohort=cohort, stage=stage, policy=policy, label=label, **v)
            )
    for key, data in [
        ("metrics", output),
        ("by_label", detail),
        ("coverage", coverage),
    ]:
        path = Path("results/phase5") / (key + ".csv")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=data[0])
            w.writeheader()
            w.writerows(data)
    print("Fictional fixture diagnostic complete. Scripted review only; not a benchmark.")


if __name__ == "__main__":
    main()
