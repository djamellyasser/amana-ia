"""Cached and adapter-driven inference. Review data is request-local to each detector instance."""

import json
import re
from collections import Counter

import joblib

from src.phase3.benchmark import model
from src.v2.common import load

from .candidate_audit import FIN, SEM, STRUCT
from .financial import amount_detector
from .financial.context_extractor import context
from .financial.role_classifier import M, rule
from .full_label_fusion import fuse
from .structured.identifier_detector import detect as identifiers
from .threshold_calibration import C

BOUNDARY = re.compile(r"[\n;|!?؟،,]|\.(?=\s|$)")


def segments(t):
    i = 0
    for j in [m.start() for m in BOUNDARY.finditer(t)] + [len(t)]:
        yield i, j, t[i:j].strip().casefold()
        i = j + 1


def neutral():
    counts = Counter(
        v
        for r in load("V2", "train")
        if not r["entities"]
        for a, b, v in segments(r["text"])
        if v
    )
    return {v for v, n in counts.items() if n >= 4}


def reverse(t, entries):
    for a, b, v in segments(t):
        m = re.fullmatch(r"\s*(\S(?:.*?\S)?)\s+[←—]\s+(.+?)\s*", t[a:b])
        if m and (l := entries.get(m[2].casefold())) and len(m[1].split()) <= 6:
            yield dict(
                start=a + m.start(1),
                end=a + m.end(1),
                label=l,
                text=m[1],
                source="cue",
                confidence=None,
            )


def financial(t, items, labels):
    return [
        dict(
            start=e["start"],
            end=e["end"],
            label=str(l),
            source="financial",
            text=e["text"],
            confidence=None,
        )
        for e, l in zip(items, labels, strict=True)
    ]


class AdaptiveHybridDetector:
    def __init__(self, adapter=None, variant=None):
        self.adapter = adapter
        self.cfg = json.load(open(C / "entity_thresholds.json"))
        self.variant = variant or json.load(open(C / "fusion_policy.json"))["variant"]
        self.base = [model(k) for k in ("E2", "E3b", "C")]
        self.neutral = neutral()
        import hashlib

        path = M / "financial_role_pipeline.joblib"
        if (
            hashlib.sha256(path.read_bytes()).hexdigest()
            != json.load(open(M / "model_metadata.json"))["sha256"]
        ):
            raise ValueError("Unexpected local model digest")
        self.classifier = joblib.load(path)
        self.role = json.load(open(C / "financial_config.json"))
        self.review_queue = []

    def components(self, t, n):
        money = amount_detector.detect(t)
        ctx = [context(t, money, i, self.role["window"]) for i in range(len(money))]
        labs = (
            []
            if not ctx
            else list(map(rule, ctx))
            if self.role["model"] == "a"
            else self.classifier.predict(ctx)
        )
        return (
            [e for b in self.base for e in b.detect(t)],
            n,
            financial(t, money, labs),
            identifiers(t),
            list(reverse(t, self.base[-1].entries)),
        )

    def combine(self, t, parts, variant, drop=None):
        base, n, fin, ids, rev = parts
        filtered = variant.startswith("guard")
        include_ids = variant != "E15a"
        include_fin = variant != "E15b"
        th = self.cfg["thresholds"][self.cfg["winner"][-1]]
        if variant == "guard_recall":
            th = self.cfg["thresholds"]["c"]
        if variant == "guard_global":
            th = self.cfg["thresholds"]["a"]
        items = (
            base
            + n
            + (fin if include_fin else [])
            + (ids if include_ids else [])
            + (rev if filtered else [])
        )
        ignored = []
        valid = []
        zones = (
            [(a, b) for a, b, v in segments(t) if v in self.neutral] if filtered else []
        )
        for e in items:
            s = e["source"]
            l = e["label"]
            reason = None
            if drop == s or (drop == "neural_fin" and s == "gliner" and l in FIN):
                reason = "ABLATION"
            elif l == "OTHER":
                reason = "AMBIGUOUS"
            elif filtered:
                if (
                    s == "gliner"
                    and l in STRUCT
                    and not any(
                        (x["label"], x["start"], x["end"]) == (l, e["start"], e["end"])
                        for x in ids + base
                    )
                ):
                    reason = "INVALID_FORMAT"
                elif l in SEM and any(
                    a <= e["start"] and b >= e["end"] for a, b in zones
                ):
                    reason = "CONTEXT_MISMATCH"
                elif l == "PERSON" and len(t[e["start"] : e["end"]].split()) < 2:
                    reason = "AMBIGUOUS"
                elif (
                    s == "gliner"
                    and l in FIN
                    and fin
                    and not any(
                        e["start"] < x["end"] and e["end"] > x["start"] for x in fin
                    )
                ):
                    reason = "CONTEXT_MISMATCH"
            if reason:
                ignored.append((e, reason))
            else:
                valid.append(e)
        result = fuse(t, valid, self.cfg["policy"], th, ignored)
        self.rejections = Counter(reason for e, reason in ignored)
        self.review_queue = [
            dict(
                start=e["start"],
                end=e["end"],
                label=e["label"],
                source=e["source"],
                reason=reason,
                requires_review=True,
            )
            for e, reason in ignored
            if reason != "DUPLICATE"
        ]
        output = []
        for e in result:
            a, b = e["start"], e["end"]
            review = e["source"] == "financial" or any(
                a < x["end"] and b > x["start"] and x["reason"] == "CONFLICT"
                for x in self.review_queue
            )
            output.append(
                dict(
                    start=a,
                    end=b,
                    label=e["label"],
                    source=e["source"],
                    text=t[a:b],
                    confidence=e.get("confidence") if e["source"] == "gliner" else None,
                    requires_review=review,
                )
            )
        return output

    def detect_from_candidates(
        self, text: str, neural_candidates: list[dict]
    ) -> list[dict]:
        neural = [dict(e, source="gliner") for e in neural_candidates]
        return self.combine(text, self.components(text, neural), self.variant)

    def detect(self, text: str) -> list[dict]:
        if self.adapter is None:
            raise RuntimeError(
                "Live inference requires a GLiNER adapter with candidates(text)"
            )
        return self.detect_from_candidates(text, self.adapter.candidates(text))

    def detect_batch(self, texts: list[str]) -> list[list[dict]]:
        outputs = []
        queues = []
        for text in texts:
            outputs.append(self.detect(text))
            queues.append(self.review_queue)
        self.batch_reviews = queues
        return outputs
