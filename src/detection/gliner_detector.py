import warnings

from .base import BaseDetector, check, windows
from .entity_fusion import Fusion


class GLiNERDetector(BaseDetector):
    def __init__(self, path, mapping, threshold=0.2):
        import torch
        from gliner import GLiNER

        self.torch = torch
        self.model = (
            GLiNER.from_pretrained(
                str(path), local_files_only=True, load_tokenizer=True
            )
            .to("cpu")
            .eval()
        )
        self.info = dict(parameters=sum(x.numel() for x in self.model.parameters()))
        self.configure(mapping, threshold)

    def configure(self, mapping, threshold):
        self.mapping = mapping
        self.supported = set(mapping.values())
        self.threshold = threshold
        self.info.update(mapping=mapping, threshold=threshold)

    def candidates(self, text):
        hits = []
        if not text.strip():
            return hits
        # Short, overlapping character windows give the label prompt room. Refuse truncation.
        with self.torch.inference_mode(), warnings.catch_warnings():
            warnings.filterwarnings("error", message=".*(truncat|exceed).*")
            for origin, part in windows(text, 192, 64):
                if not part.strip():
                    continue
                tokenizer = self.model.data_processor.transformer_tokenizer
                prompt = " ".join("<<ENT>> " + s for s in self.mapping) + " <<SEP>> "
                if (
                    len(tokenizer.encode(prompt + part, truncation=False))
                    > min(tokenizer.model_max_length, 512) - 16
                ):
                    raise ValueError("GLiNER token budget exceeded")
                for p in self.model.predict_entities(
                    part, list(self.mapping), flat_ner=False, threshold=0.199999
                ):
                    a, b = origin + p["start"], origin + p["end"]
                    hits.append(
                        dict(
                            text=text[a:b],
                            start=a,
                            end=b,
                            label=self.mapping[p["label"]],
                            confidence=float(p["score"]),
                            source="gliner",
                        )
                    )
        return check(text, hits)

    def detect(self, text):
        return filter_candidates(text, self.candidates(text), self.threshold)


def filter_candidates(text, hits, threshold):
    return Fusion(thresholds={"gliner": threshold}).merge(text, hits)
