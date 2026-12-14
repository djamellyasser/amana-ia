from .adaptive_hybrid_detector import AdaptiveHybridDetector
from .candidate_audit import R, cached, json, pd, subset
from .threshold_calibration import C, score

variants = ["E15a", "E15b", "E15c", "guard", "guard_recall", "guard_global"]


def main():
    rows = subset("calibration")
    d = AdaptiveHybridDetector(variant="guard")
    parts = [
        d.components(r["text"], n)
        for r, n in zip(rows, cached("E6B", "calibration", rows, True))
    ]
    trials = []
    for v in variants:
        preds = [d.combine(r["text"], p, v) for r, p in zip(rows, parts)]
        trials.append(dict(variant=v, **score(rows, preds)))
    best = max(trials, key=lambda x: (x["fpr"] <= 0.1, x["objective"], x["f1"]))
    print(pd.DataFrame(trials).to_string(index=False))
    pd.DataFrame(trials).to_csv(R / "selection.csv", index=False)
    (C / "fusion_policy.json").write_text(json.dumps(best, indent=2))


if __name__ == "__main__":
    main()
