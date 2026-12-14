from importlib.metadata import version
from importlib.util import find_spec

from .base import BaseDetector, windows
from .entity_fusion import Fusion

MAP = {
    "PERSON": "PERSON",
    "LOCATION": "LOCATION",
    "PHONE_NUMBER": "PHONE",
    "EMAIL_ADDRESS": "EMAIL",
    "CREDIT_CARD": "CARD_NUMBER",
}


class PresidioDetector(BaseDetector):
    def __init__(self, language="en"):
        from presidio_analyzer import AnalyzerEngine
        from presidio_analyzer.nlp_engine import NlpEngineProvider

        name = {"fr": "fr_core_news_sm", "en": "en_core_web_lg"}[language]
        if find_spec(name) is None:
            raise FileNotFoundError(name)
        self.language = language
        if language == "en":
            self.engine = AnalyzerEngine()
        else:
            provider = NlpEngineProvider(
                nlp_configuration={
                    "nlp_engine_name": "spacy",
                    "models": [{"lang_code": language, "model_name": name}],
                }
            )
            self.engine = AnalyzerEngine(
                nlp_engine=provider.create_engine(), supported_languages=[language]
            )
        active = self.engine.registry.get_recognizers(
            language=language, all_fields=True
        )
        native = {k for rec in active for k in rec.supported_entities}
        self.supported = {MAP[x] for x in native if x in MAP}
        self.info = dict(
            language=language,
            package=name,
            version=version(name),
            recognizers=[r.name for r in active],
            native=sorted(native),
        )

    def detect(self, text):
        hits = []
        for offset, part in windows(text, 20000, 256):
            if not part.strip():
                continue
            for x in self.engine.analyze(text=part, language=self.language):
                if x.entity_type in MAP:
                    a, b = x.start + offset, x.end + offset
                    hits.append(
                        dict(
                            start=a,
                            end=b,
                            text=text[a:b],
                            label=MAP[x.entity_type],
                            source="presidio",
                            confidence=float(x.score),
                        )
                    )
        return Fusion().merge(text, hits)
