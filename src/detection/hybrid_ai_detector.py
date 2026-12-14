from .base import BaseDetector
from .entity_fusion import Fusion


class HybridAI(BaseDetector):
    def __init__(self, *components, fusion=None):
        self.components = components
        self.supported = set().union(*(c.supported for c in components))
        self.fusion = fusion or Fusion()

    def detect(self, text):
        return self.fusion.merge(
            text, [p for c in self.components for p in c.detect(text)]
        )
