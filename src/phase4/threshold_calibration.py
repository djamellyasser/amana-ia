"""One-coordinate sweeps with all competing sources active."""

from src.detection.gliner_detector import filter_candidates
from src.evaluation.metrics import metrics
from src.phase3.benchmark import model

from .candidate_audit import Counter, K, Path, R, cached, choice, json, key, pd, subset
from .full_label_fusion import fuse

C = Path("configs/phase4")
grid = [i / 100 for i in range(20, 96, 5)]
from src.data.loader import LABELS

labels = sorted(set(LABELS) - {"RIB", "RIP", "NIN", "NIF", "CCP"})


def rates(tp, fp, fn):
    return dict(
        **metrics(tp, fp, fn),
        f2=5 * tp / (5 * tp + fp + 4 * fn) if tp + fp + fn else None,
    )


def objective(d):
    return d["f2"] - 0.35 * d["fpr"] - 0.10 * d["miss"]


def score(rows, preds, label=None):
    tp = fp = fn = neg = flag = miss = lt = lf = ln = 0
    for r, p in zip(rows, preds, strict=True):
        g = set(map(key, r["entities"]))
        q = set(map(key, p))
        a = g & q
        b = q - g
        c = g - q
        tp += len(a)
        fp += len(b)
        fn += len(c)
        neg += not g
        flag += not g and bool(q)
        miss += bool(c)
        if label:
            lt += sum(x[2] == label for x in a)
            lf += sum(x[2] == label for x in b)
            ln += sum(x[2] == label for x in c)
    d = dict(
        **rates(tp, fp, fn),
        negative=neg,
        flagged=flag,
        fpr=flag / neg,
        positive=len(rows) - neg,
        missed=miss,
        miss=miss / (len(rows) - neg),
        retained=tp + fp,
    )
    d["objective"] = objective(d)
    if label:
        d.update({"label_" + k: v for k, v in rates(lt, lf, ln).items()})
    return d


def inputs(rows):
    assert [r["id"] for r in rows] == [r["id"] for r in subset("calibration")]
    base = [model(n) for n in ("E2", "E3b", "C")]
    return [
        ([x for b in base for x in b.detect(r["text"])], p)
        for r, p in zip(rows, cached("E6B", "calibration", rows, True))
    ]


def optimize(rows, pairs, log, fold):
    threshold = choice()
    assert labels == sorted(json.load(open(K / "checkpoints/E6B.json"))["labels"])

    def trial(name, policy, th, l=None, v=None):
        pred = []
        for r, (b, n) in zip(rows, pairs):
            t = r["text"]
            if name.startswith("E11"):
                n = filter_candidates(t, n, threshold)
            pred.append(fuse(t, b + n, policy, th))
        d = dict(
            experiment=name, fold=fold, label=l, threshold=v, **score(rows, pred, l)
        )
        log.append(d)
        return d

    def best(a):
        return max(a, key=lambda d: (d["objective"], d["f1"]))

    pol = best([trial("E11" + p, p, {}) for p in "abc"])["experiment"][-1]
    glob = best([trial("global", pol, dict.fromkeys(labels, v), None, v) for v in grid])
    base = dict.fromkeys(labels, glob["threshold"])
    configs = {k: base.copy() for k in "abcd"}
    counts = Counter(e["label"] for _, n in pairs for e in n)
    for l in labels:
        sweep = [trial("sweep", pol, {**base, l: v}, l, v) for v in grid]
        if counts[l] < 25 or sweep[0]["label_tp"] + sweep[0]["label_fn"] < 25:
            continue
        for k, metric in zip("bcd", ["f1", "f2", "recall"]):
            options = [
                d
                for d in sweep
                if k != "d"
                or (d["label_precision"] or 0) >= 0.70
                and d["fpr"] <= glob["fpr"] + 0.01
            ]
            if options:
                configs[k][l] = max(
                    options,
                    key=lambda d: (
                        d["label_" + metric] or 0,
                        d["objective"],
                        -abs(d["threshold"] - glob["threshold"]),
                    ),
                )["threshold"]
    winner = best([trial("E12" + k, pol, v) for k, v in configs.items()])["experiment"]
    return dict(policy=pol, thresholds=configs, winner=winner)


def main():
    rows = subset("calibration")
    pairs = inputs(rows)
    log = []
    for i in [0, 1]:
        groups = sorted(set(r["template_id"] for r in rows))[i::2]
        tr, va = (
            [
                [r, p]
                for r, p in zip(rows, pairs)
                if (r["template_id"] in groups) == flag
            ]
            for flag in [False, True]
        )
        cfg = optimize(*zip(*tr), log, i)
        for k, th in cfg["thresholds"].items():
            log.append(
                dict(
                    experiment="heldout_E12" + k,
                    fold=i,
                    **score(
                        [r for r, p in va],
                        [fuse(r["text"], b + n, cfg["policy"], th) for r, (b, n) in va],
                    ),
                )
            )
    cfg = optimize(rows, pairs, log, "all")
    print(cfg)
    (C / "entity_thresholds.json").write_text(json.dumps(cfg, indent=2))
    pd.DataFrame(log).to_csv(R / "threshold_search.csv", index=False)


if __name__ == "__main__":
    main()
