from abc import ABC, abstractmethod

from src.data.schema import LABELS


def check(text, predictions):
    for p in predictions:
        i, j = p["start"], p["end"]
        if not (
            0 <= i < j <= len(text)
            and text[i:j] == p["text"]
            and p["label"] in LABELS
            and p["source"]
        ):
            raise ValueError("Invalid source, offset or mapping")
        p.setdefault("confidence", None)
    return predictions


class BaseDetector(ABC):
    @abstractmethod
    def detect(self, text: str) -> list[dict]: ...
    def detect_batch(self, texts: list[str]) -> list[list[dict]]:
        return [self.detect(s) for s in texts]


class Legacy(BaseDetector):
    def __init__(self, model):
        self.model = model
        self.supported = model.supported

    def detect(self, text):
        return check(text, self.model.detect(text))


def windows(text, width=256, overlap=64):
    if not 0 <= overlap < width:
        raise ValueError("Invalid overlap")
    start = 0
    while start < len(text):
        end = min(len(text), start + width)
        if end < len(text):
            cut = text.rfind(" ", end - (width - overlap) // 2, end)
            if cut > start + overlap:
                end = cut
        yield start, text[start:end]
        if end == len(text):
            break
        start = end - overlap
