from .dictionary_detector import resolve
from .regex_detector import RegexDetector


class HybridDictionaryDetector:
    def __init__(self, dictionary, priority="longest"):
        self.regex = RegexDetector(mode="E2")
        self.dictionary = dictionary
        self.supported = self.regex.supported | dictionary.supported
        self.priority = priority

    def detect(self, text):
        return resolve(
            self.regex.detect(text) + self.dictionary.detect(text), self.priority
        )
