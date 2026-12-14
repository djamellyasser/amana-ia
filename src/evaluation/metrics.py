from collections import Counter, defaultdict
from time import perf_counter_ns

import numpy as np

from src.data.loader import LABELS, records, save

from .error_analysis import diagnostics, errors


def spans(items):
    return Counter((e["start"], e["end"], e["label"]) for e in items)


def match(gold, predictions):
    g, p = spans(gold), spans(predictions)
    return g & p, p - g, g - p


def metrics(tp, fp, fn):
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        precision=tp / (tp + fp) if tp + fp else None,
        recall=tp / (tp + fn) if tp + fn else None,
        f1=2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
    )


def summarize(counts, labels):
    by_label = [metrics(*counts[l]) for l in labels]
    f = [x["f1"] for x in by_label if x["f1"] is not None]
    result = metrics(*(sum(counts[l][k] for l in labels) for k in range(3)))
    return dict(
        **result,
        micro_f1=result["f1"],
        macro_f1=sum(f) / len(f) if f else None,
        macro_classes=len(f),
    )


def evaluate(detector, rows, experiment, supported, common=None):
    groups = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    durations = []
    mistakes = Counter()
    signals = Counter()
    negatives = negative_fp = 0
    missed_docs = Counter()
    language_counts = defaultdict(lambda: [0, 0])
    for r in rows:
        text = r["text"]
        start = perf_counter_ns()
        pred = detector.detect(text)
        durations.append((perf_counter_ns() - start) / 1e6)
        if any(e["label"] not in supported for e in pred):
            raise ValueError("Undeclared prediction label")
        gold = r["entities"]
        lang = r["language"]
        if not gold:
            negatives += 1
            negative_fp += bool(pred)
        hits, extra, missed = match(gold, pred)
        missed_docs["all"] += bool(missed)
        missed_docs["supported"] += any(l in supported for _, _, l in missed)
        missed_docs["common"] += any(l in (common or ()) for _, _, l in missed)
        keys = [
            ("overall", "dev"),
            ("language", lang),
            ("document", r["document_type"]),
        ]
        for k in keys:
            groups[k]
        for index, bag in enumerate((hits, extra, missed)):
            for (_, _, l), n in bag.items():
                for k in keys:
                    groups[k][l][index] += n
                if index != 1:
                    language_counts[lang, l][index // 2] += n
        for err, l, t in errors(missed, extra):
            mistakes[lang, err, l, t] += 1
        signals.update(diagnostics(text, missed, extra, lang))
    out = defaultdict(list)
    for (group, value), counts in groups.items():
        scopes = {"all": LABELS, "supported": sorted(supported)}
        if common:
            scopes["common"] = sorted(common)
        for scope, labels in scopes.items():
            row = dict(experiment=experiment, scope=scope, **summarize(counts, labels))
            if group == "overall":
                row.update(
                    negative_docs=negatives,
                    documents_with_fn=missed_docs[scope],
                    negative_fp=negative_fp,
                    negative_fpr=negative_fp / negatives if negatives else None,
                )
                out["overall_metrics"].append(row)
            else:
                out["per_" + group + "_metrics"].append({group: value, **row})
        if group == "overall":
            for l in LABELS:
                out["per_entity_metrics"].append(
                    dict(
                        experiment=experiment,
                        label=l,
                        supported=l in supported,
                        **metrics(*counts[l]),
                    )
                )
    for (lang, l), (tp, fn) in language_counts.items():
        out["language_recall"].append(
            dict(
                experiment=experiment,
                language=lang,
                label=l,
                tp=tp,
                fn=fn,
                recall=tp / (tp + fn),
            )
        )
        if (
            l in supported
            and fn
            and any(
                k == l and h and not m for (_, k), (h, m) in language_counts.items()
            )
        ):
            signals["language-specific failure", lang, l] += fn
    for (lang, err, l, t), n in mistakes.items():
        out["error_analysis"].append(
            dict(
                experiment=experiment,
                language=lang,
                category=err,
                gold=l,
                predicted=t,
                count=n,
            )
        )
    for (signal, lang, l), n in signals.items():
        out["review_flags"].append(
            dict(experiment=experiment, signal=signal, language=lang, label=l, count=n)
        )
    if durations:
        out["latency_metrics"].append(
            dict(
                experiment=experiment,
                documents=len(durations),
                mean_ms=np.mean(durations),
                median_ms=np.median(durations),
                p95_ms=np.percentile(durations, 95),
                docs_per_second=1000 / np.mean(durations),
            )
        )
    return out


def benchmark(detectors):
    data = defaultdict(list)
    common = set.intersection(*(set(d.supported) for d in detectors.values()))
    for name, d in detectors.items():
        for file, rows in evaluate(
            d, records("dev"), name, d.supported, common
        ).items():
            data[file].extend(rows)
    return {key: save("regex", key, rows) for key, rows in data.items()}
