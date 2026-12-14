"""Single-document, in-memory review. Offsets are half-open Python code points."""

import json
from dataclasses import dataclass
from pathlib import Path

import regex

from src.phase4.financial.currency_patterns import PATTERN

LABELS = frozenset(
    json.loads((Path(__file__).resolve().parents[2] / "schema.json").read_text())
)
FIN = frozenset(("SALARY", "BALANCE", "LOAN_AMOUNT", "TRANSACTION_AMOUNT"))
POLICIES = ("full", "complaint", "financial")


@dataclass(frozen=True, slots=True)
class Span:
    start: int
    end: int
    label: str
    group: int | None = None


def boundaries(text):
    if not isinstance(text, str) or regex.search(r"[\ud800-\udfff]", text):
        raise ValueError("Expected Unicode scalar text")
    return {0, *(m.end() for m in regex.finditer(r"\X", text))}


def masks(text, s, policy):
    if policy not in POLICIES:
        raise ValueError("Unknown policy")
    return not (
        policy == "financial"
        and s.label in FIN
        and PATTERN.fullmatch(text[s.start : s.end])
    )


class Review:
    """Edit through the methods below. A repeat group is a reviewer assertion."""

    def __init__(self, text, predictions=(), policy="full"):
        self.set_policy(policy)
        self.replace_document(text, predictions)

    @property
    def text(self):
        return self._text

    @property
    def spans(self):
        return self._spans

    @property
    def policy(self):
        return self._policy

    @property
    def approved(self):
        return self._approved

    def set_policy(self, policy):
        if policy not in POLICIES:
            raise ValueError("Unknown policy")
        self._policy = policy
        self._approved = False

    def replace_document(self, text, predictions=()):
        self._approved = False
        edges = boundaries(text)
        new = []
        for p in predictions:
            s = Span(p["start"], p["end"], p["label"])
            self._check(s, edges)
            if "text" in p and text[s.start : s.end] != p["text"]:
                raise ValueError("Stale prediction")
            new.append(s)
        self._text = text
        self._edges = edges
        self._spans = tuple(new)

    @staticmethod
    def _check(s, edges):
        if (
            type(s) is not Span
            or type(s.start) is not int
            or type(s.end) is not int
            or s.start >= s.end
            or s.start not in edges
            or s.end not in edges
        ):
            raise ValueError("Invalid offsets or split grapheme")
        if s.label not in LABELS or (
            s.group is not None and (type(s.group) is not int or s.group < 1)
        ):
            raise ValueError("Invalid label or repeat group")

    def add(self, s):
        self._check(s, self._edges)
        self._approved = False
        self._spans += (s,)

    def edit(self, index, s):
        self._check(s, self._edges)
        self._change(index, (s,))

    def remove(self, index):
        self._change(index, ())

    def _change(self, index, replacement):
        if not 0 <= index < len(self.spans):
            raise ValueError("No such span")
        self._approved = False
        self._spans = self.spans[:index] + replacement + self.spans[index + 1 :]

    def ordered(self):
        ordered = sorted(self.spans, key=lambda s: s.start)
        end = 0
        for s in ordered:
            self._check(s, self._edges)
            if s.start < end:
                raise ValueError("Resolve overlapping spans first")
            end = s.end
        return ordered

    def approve(self):
        self.ordered()
        self._approved = True

    def export(self):
        if not self.approved:
            raise PermissionError("Review and approve first")
        return self.preview()

    def preview(self):
        # Number by first appearance. No value-to-token map persists.
        assigned = {}
        counters = {}
        pieces = []
        pos = 0
        for i, s in enumerate(self.ordered()):
            if not masks(self.text, s, self.policy):
                continue
            prefix = "CARD" if s.label == "CARD_NUMBER" else s.label
            key = (prefix, s.group if s.group is not None else -i - 1)
            if key not in assigned:
                while True:
                    counters[prefix] = counters.get(prefix, 0) + 1
                    token = f"[{prefix}_{counters[prefix]}]"
                    if token not in self.text:
                        break
                assigned[key] = token
            pieces.extend([self.text[pos : s.start], assigned[key]])
            pos = s.end
        return "".join(pieces) + self.text[pos:]
