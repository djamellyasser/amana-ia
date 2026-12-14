from .base import BaseDetector, check

MAP = {"PER": "PERSON", "LOC": "LOCATION"}


def aggregate(text, tokens, source="xlmr"):
    """Decode BIO, BIOES or BILOU with original string slices and mean token score."""
    spans = []
    active = None

    def flush():
        nonlocal active
        if active:
            a, b, label, scores = active
            while a < b and text[a].isspace():
                a += 1
            while b > a and text[b - 1].isspace():
                b -= 1
            if b > a:
                spans.append(
                    dict(
                        text=text[a:b],
                        start=a,
                        end=b,
                        label=label,
                        confidence=sum(scores) / len(scores),
                        source=source,
                    )
                )
        active = None

    for i, j, tag, score in tokens:
        if i == j:
            continue
        prefix, _, kind = tag.partition("-")
        label = MAP.get(kind)
        if not label or prefix not in ("B", "I", "L", "U", "S", "E"):
            flush()
            continue
        if prefix in ("B", "U", "S") or active and label != active[2]:
            flush()
        if active:
            active[1] = max(active[1], j)
            active[3].append(score)
        else:
            active = [i, j, label, [score]]
        if prefix in ("U", "S", "L", "E"):
            flush()
    flush()
    return check(text, spans)


class XLMRDetector(BaseDetector):
    supported = set(MAP.values())

    def __init__(self, path, source="xlmr"):
        import torch
        from transformers import AutoModelForTokenClassification, AutoTokenizer

        self.source = source
        self.tokenizer = AutoTokenizer.from_pretrained(
            path, local_files_only=True, use_fast=True, trust_remote_code=False
        )
        if not self.tokenizer.is_fast:
            raise ValueError("Fast tokenizer required")
        self.model = AutoModelForTokenClassification.from_pretrained(
            path, local_files_only=True, use_safetensors=True, trust_remote_code=False
        ).eval()
        self.tags = {int(k): v for k, v in self.model.config.id2label.items()}
        if not {"B-PER", "B-LOC"} <= set(self.tags.values()):
            raise ValueError("Unexpected NER head")
        self.info = dict(
            tags=self.tags,
            parameters=sum(x.numel() for x in self.model.parameters()),
            source=source,
        )
        self.limit = min(
            512,
            self.tokenizer.model_max_length,
            self.model.config.max_position_embeddings,
        )
        self.torch = torch

    def detect(self, text):
        if not text.strip():
            return []
        windows = self.tokenizer(
            text,
            truncation=True,
            max_length=self.limit,
            stride=96,
            return_overflowing_tokens=True,
            return_offsets_mapping=True,
        )
        # A token may occur in two windows. Retain its most central prediction before decoding.
        tokens = {}
        with self.torch.inference_mode():
            for k, offsets in enumerate(windows["offset_mapping"]):
                inputs = {
                    key: self.torch.tensor([windows[key][k]])
                    for key in self.tokenizer.model_input_names
                    if key in windows
                }
                probs, indices = self.model(**inputs).logits[0].softmax(-1).max(-1)
                for n, ((a, b), score, idx) in enumerate(
                    zip(offsets, probs.tolist(), indices.tolist(), strict=True)
                ):
                    if a == b:
                        continue
                    central = min(n, len(offsets) - n - 1)
                    if central > tokens.get((a, b), (-1,))[0]:
                        tokens[a, b] = (central, self.tags[idx], score)
        return aggregate(
            text,
            [(a, b, v[1], v[2]) for (a, b), v in sorted(tokens.items())],
            self.source,
        )
