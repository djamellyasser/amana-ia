from collections import defaultdict

from src.data.loader import LABELS, save
from src.detection.dictionary_detector import DictionaryDetector
from src.detection.hybrid_dictionary_detector import HybridDictionaryDetector
from src.detection.regex_detector import RegexDetector
from src.evaluation.metrics import evaluate, match

from .common import load

# V1 has no context metadata. Identify known prose constructions for scoring only.
PROSE = (
    "je m’appelle",
    "اسمي",
    "أنا",
    "ana",
    "je réside à",
    "أقيم في",
    "نسكن في",
    "nsken f",
    "appelez-moi au",
    "اتصلوا بي على",
    "عيطولي في",
    "3aytouli f",
    "contactez-moi على",
    "écrivez-moi à",
    "راسلوني على",
    "ابعثولي في",
    "b3atouli f",
    "envoyez الرد إلى",
    "je gagne chaque mois",
    "أتقاضى شهريا",
    "نخلص فالشهر",
    "nkhales f chhar",
    "سالايري هو",
    "signé par",
    "من عند",
    "men 3and",
    "نبعث ل",
    "neb3at l",
)


class Capture:
    def __init__(self, detector):
        self.detector = detector
        self.outputs = []

    def detect(self, text):
        pred = self.detector.detect(text)
        self.outputs.append(pred)
        return pred


def contexts(version, rows):
    if version == "V1":
        return [
            [
                dict(
                    kind="implicit"
                    if row["text"][: e["start"]].casefold().rstrip().endswith(PROSE)
                    else "explicit"
                )
                for e in row["entities"]
            ]
            for row in rows
        ]
    result = []
    for r, m in zip(rows, load(version, meta=True), strict=True):
        assert r["id"] == m["id"]
        result.append(
            [
                dict(**a, familiar=m.get("cue_partition") == "train")
                for a in m["contexts"]
            ]
        )
    return result


def stratify(rows, preds, metadata, values, supported, version):
    counts = defaultdict(lambda: [0, 0])
    for r, p, ctx in zip(rows, preds, metadata, strict=True):
        hits, _, _ = match(r["entities"], p)
        for e, c in zip(r["entities"], ctx, strict=True):
            l = e["label"]
            status = "seen" if e["text"] in values[l] else "unseen"
            success = int((e["start"], e["end"], l) in hits)
            parts = [status, c["kind"]]
            if version == "V2":
                cue = "familiar" if c["familiar"] else "novel"
                parts.append(status + "_" + cue)
                if c["family"] and status == "unseen":
                    parts.append("family_holdout")
            for group in ["all", l] + (["supported"] if l in supported else []):
                for part in parts:
                    a = counts[group, part]
                    a[0] += success
                    a[1] += 1
    results = []
    for group in ["all", "supported", *LABELS]:
        out = dict(group=group)
        parts = ["seen", "unseen", "explicit", "implicit"]
        if version == "V2":
            parts += [
                "seen_familiar",
                "seen_novel",
                "unseen_familiar",
                "unseen_novel",
                "family_holdout",
            ]
        for part in parts:
            t, n = counts[group, part]
            out[part + "_tp"] = t
            out[part + "_n"] = n
            out[part] = t / n if n else None
        for key, x, y in [
            ("value_gap", "seen", "unseen"),
            ("context_gap", "explicit", "implicit"),
        ]:
            out[key] = out[x] - out[y] if None not in (out[x], out[y]) else None
        results.append(out)
    return results


def run(group):
    outputs = defaultdict(list)
    for train, versions in [("V1", ["V1"]), ("V2", ["V2", "challenge"])]:
        values = defaultdict(set)
        for r in load(train, "train"):
            for e in r["entities"]:
                values[e["label"]].add(e["text"])
        normalized = DictionaryDetector(load(train, "train"), True)
        if group == "dictionary":
            detectors = {
                "E3a": DictionaryDetector(load(train, "train")),
                "E3b": normalized,
            }
        elif group == "hybrid_dictionary":
            detectors = {
                "E1": RegexDetector(mode="E1"),
                "E2": RegexDetector(mode="E2"),
                "E4": HybridDictionaryDetector(normalized),
            }
        else:
            raise ValueError(group)
        for version in versions:
            rows = list(load(version))
            meta = contexts(version, rows)
            for name, d in detectors.items():
                capture = Capture(d)
                result = evaluate(capture, rows, name, d.supported)
                for summary in result["overall_metrics"]:
                    labels = LABELS if summary["scope"] == "all" else d.supported
                    n = sum(
                        any(e["label"] in labels for e in r["entities"]) for r in rows
                    )
                    summary.update(
                        positive_docs=n,
                        missed_rate=summary["documents_with_fn"] / n if n else None,
                    )
                for file, records in result.items():
                    outputs[file].extend(
                        dict(dataset=version, **item) for item in records
                    )
                outputs["strata"].extend(
                    dict(dataset=version, experiment=name, **item)
                    for item in stratify(
                        rows, capture.outputs, meta, values, d.supported, version
                    )
                )
                if name.startswith("E3"):
                    outputs["inventory"].append(
                        dict(
                            dataset=version,
                            experiment=name,
                            surfaces=len(d.labels),
                            ambiguous=d.ambiguous,
                        )
                    )
    return {k: save("v2/" + group, k, v) for k, v in outputs.items()}


def combine():
    import pandas as pd

    from .common import RESULT

    tables = {}
    for key in [
        "strata",
        "overall_metrics",
        "latency_metrics",
        "per_entity_metrics",
        "per_language_metrics",
        "per_document_metrics",
    ]:
        frame = pd.concat(
            [
                pd.read_csv(RESULT / f"{g}/{key}.csv")
                for g in ["dictionary", "hybrid_dictionary"]
            ],
            ignore_index=True,
        )
        tables[key] = save(
            "v2/generalization", key, frame.sort_values(["dataset", "experiment"])
        )
    return tables


if __name__ == "__main__":
    for group in ["dictionary", "hybrid_dictionary"]:
        run(group)
    combine()
