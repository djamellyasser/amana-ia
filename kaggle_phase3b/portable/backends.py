"""Device-aware inference, keeping Phase 3 decoding and offset contracts."""

import json
import warnings
from pathlib import Path

from src.detection.base import check, windows
from src.detection.gliner_detector import GLiNERDetector
from src.detection.xlmr_detector import XLMRDetector, aggregate


def snapshots(repos):
    from huggingface_hub import HfApi

    result = {}
    for role, repo in repos.items():
        info = HfApi(token=False).model_info(repo)
        files = {s.rfilename for s in info.siblings}
        config = "gliner_config.json" if role == "gliner" else "config.json"
        if (
            config not in files
            or role != "backbone"
            and "model.safetensors" not in files
        ):
            raise ValueError("Missing safe assets for " + repo)
        result[role] = {"repo": repo, "revision": info.sha}
    return result


def acquire(spec):
    from huggingface_hub import snapshot_download

    dirs = {}
    for key, item in spec.items():
        dirs[key] = Path(
            snapshot_download(
                item["repo"],
                revision=item["revision"],
                token=False,
                allow_patterns=["*.json", "*.model", "*.txt"]
                + ([] if key == "backbone" else ["model.safetensors"]),
            )
        )
        config = json.loads(
            (
                dirs[key] / ("gliner_config.json" if key == "gliner" else "config.json")
            ).read_text()
        )
        if key == "gliner" and config.get("model_name") != spec["backbone"]["repo"]:
            raise ValueError("Unexpected GLiNER backbone")
        if key in ("xlmr", "distil") and not {"B-PER", "B-LOC"} <= set(
            config["id2label"].values()
        ):
            raise ValueError("Unverified NER labels")
    if "gliner" in dirs:
        # Resolve the exact backbone path without relying on the hub's moving main ref.
        import tempfile

        pinned = Path(tempfile.mkdtemp(prefix="aman-gliner-"))
        original = dirs["gliner"]
        for item in original.iterdir():
            if item.name != "gliner_config.json" and item.suffix in {
                ".json",
                ".safetensors",
                ".txt",
                ".model",
            }:
                (pinned / item.name).symlink_to(item.resolve())
        settings = json.loads((original / "gliner_config.json").read_text())
        settings["model_name"] = str(dirs["backbone"])
        (pinned / "gliner_config.json").write_text(
            json.dumps(settings), encoding="utf8"
        )
        dirs["gliner"] = pinned
    return dirs


class TokenNER(XLMRDetector):
    def __init__(self, path, source, device):
        super().__init__(str(path), source)
        self.model.to(device)
        self.device = device
        self.tokenizer.padding_side = "right"

    def batch(self, texts):
        tok = self.tokenizer(
            texts,
            padding=True,
            truncation=True,
            max_length=self.limit,
            return_overflowing_tokens=True,
            return_offsets_mapping=True,
            stride=96,
            return_tensors="pt",
        )
        store = [{} for _ in texts]
        for start in range(0, len(tok["input_ids"]), len(texts)):
            sl = slice(start, start + len(texts))
            inputs = {
                k: tok[k][sl].to(self.device)
                for k in self.tokenizer.model_input_names
                if k in tok
            }
            scores, tags = self.model(**inputs).logits.float().softmax(-1).max(-1)
            for j, (probs, ids) in enumerate(zip(scores.tolist(), tags.tolist())):
                i = start + j
                hits = store[int(tok["overflow_to_sample_mapping"][i])]
                n = int(tok["attention_mask"][i].sum())
                for k, ((a, b), pr, idx) in enumerate(
                    zip(tok["offset_mapping"][i].tolist(), probs, ids)
                ):
                    if a >= b:
                        continue
                    distance = min(k, n - 1 - k)
                    if distance > hits.get((a, b), (-1,))[0]:
                        hits[a, b] = (distance, self.tags[idx], pr)
        return [
            aggregate(
                t,
                [(a, b, tag, prob) for (a, b), (_, tag, prob) in sorted(h.items())],
                self.source,
            )
            for t, h in zip(texts, store, strict=True)
        ]

    def detect(self, text):
        with self.torch.inference_mode():
            return self.batch([text])[0]


class SpanNER(GLiNERDetector):
    def __init__(self, path, mapping, device):
        super().__init__(path, mapping)
        self.model.to(device)
        self.supported.discard(None)
        self.discarded = 0

    def batch(self, texts):
        hits = [[] for _ in texts]
        pieces = [
            (i, a, p)
            for i, t in enumerate(texts)
            for a, p in windows(t, 192, 64)
            if p.strip()
        ]
        labels = list(self.mapping)
        tok = self.model.data_processor.transformer_tokenizer
        prefix = " ".join("<<ENT>> " + x for x in labels) + " <<SEP>> "
        for start in range(0, len(pieces), len(texts)):
            chunk = pieces[start : start + len(texts)]
            parts = [w for _, _, w in chunk]
            if any(
                len(tok.encode(prefix + w, truncation=False))
                > min(tok.model_max_length, 512) - 16
                for w in parts
            ):
                raise ValueError("Prompt plus window exceeds safe token budget")
            with warnings.catch_warnings():
                warnings.filterwarnings("error", message=".*(truncat|exceed).*")
                batch = getattr(self.model, "batch_predict_entities", None)
                if batch is not None:
                    result = batch(parts, labels, flat_ner=False, threshold=0.199999)
                else:
                    result = [
                        self.model.predict_entities(
                            w, labels, flat_ner=False, threshold=0.199999
                        )
                        for w in parts
                    ]
            for (i, origin, w), pred in zip(chunk, result, strict=True):
                for x in pred:
                    l = self.mapping[x["label"]]
                    if l is None:
                        self.discarded += 1
                        continue
                    a, b = int(x["start"]), int(x["end"])
                    if not 0 <= a < b <= len(w) or w[a:b] != x["text"]:
                        raise ValueError("GLiNER offset mismatch")
                    hits[i].append(
                        dict(
                            text=w[a:b],
                            label=l,
                            start=origin + a,
                            end=origin + b,
                            confidence=float(x["score"]),
                            source="gliner",
                        )
                    )
        return [check(t, h) for t, h in zip(texts, hits, strict=True)]
