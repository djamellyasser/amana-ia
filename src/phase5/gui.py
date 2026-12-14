"""Loopback-only browser interface for a single in-memory Phase 5 review."""

import argparse
import json
from dataclasses import replace
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

from .evaluate import fields
from .replay import detector, fixtures
from .review import LABELS, Review, Span, masks

WEB = Path(__file__).with_name("web")
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}
DETECTOR_ERRORS = (ImportError, OSError, KeyError, ValueError, RuntimeError)


def system(*args):
    """Load optional local GLiNER weights only after a user requests analysis."""
    import json

    from src.data.loader import ROOT
    from src.detection.gliner_detector import GLiNERDetector
    from src.phase3.optional import checkpoint

    config = json.loads((ROOT / "configs/phase3.json").read_text("utf-8"))
    return GLiNERDetector(checkpoint("gliner"), config["prompts"]["expanded"], 0.7)


def browser_span(text, selection, label):
    """Map textarea UTF-16 offsets, accounting for its LF-only value."""
    start, end, selected = (selection[key] for key in ("start", "end", "text"))
    if type(start) is not int or type(end) is not int or not 0 <= start < end:
        raise ValueError("Select text in the original document first.")
    offsets = {0: 0}
    units = 0
    for index, char in enumerate(text):
        if char == "\n" and index and text[index - 1] == "\r":
            offsets[units] = index + 1
            continue
        units += 2 if ord(char) > 0xFFFF else 1
        offsets[units] = index + 1
    if start not in offsets or end not in offsets:
        raise ValueError(
            "Selection falls outside the text or splits a Unicode character."
        )
    a, b = offsets[start], offsets[end]
    if text[a:b].replace("\r\n", "\n").replace("\r", "\n") != selected:
        raise ValueError("Selection does not match the original document.")
    return Span(a, b, label)


class Session:
    def __init__(self):
        self.review = Review("")
        self.lock = Lock()
        self.revision = 0
        self.source = ""
        self.pasted = False
        self.model = None

    def get_model(self):
        if self.model is None:
            self.model = detector()
        return self.model

    def snapshot(self):
        r = self.review
        try:
            preview, problem = r.preview(), ""
        except ValueError as exc:
            preview, problem = None, str(exc)
        return {
            "revision": self.revision,
            "text": r.text,
            "source": self.source,
            "can_analyze": self.pasted and bool(r.text.strip()),
            "policy": r.policy,
            "approved": r.approved,
            "preview": preview,
            "problem": problem,
            "unmasked": bool(r.text) and preview == r.text,
            "labels": sorted(LABELS),
            "spans": [
                {
                    "start": s.start,
                    "end": s.end,
                    "label": s.label,
                    "group": s.group,
                    "text": r.text[s.start : s.end],
                    "masked": masks(r.text, s, r.policy),
                }
                for s in r.spans
            ],
        }

    def analyze(self):
        r = self.review
        if not self.pasted or not r.text.strip():
            raise ValueError("Enter a local document to analyze.")
        try:
            model = self.get_model()
            try:
                if model.adapter is None:
                    model.adapter = system("E6", None)
                predictions = model.detect(r.text)
                mode = "Local E2 rules + GLiNER proposals"
            except DETECTOR_ERRORS:
                predictions = model.detect_from_candidates(r.text, [])
                mode = (
                    "Local E2 CPU rules · GLiNER unavailable; see docs/phase5-gui.md "
                    "for the dependency and checkpoint setup"
                )
            candidates = Review(r.text, predictions, r.policy).ordered()
        except DETECTOR_ERRORS:
            self.source = (
                "Local text · Detection unavailable. Continue with manual review."
            )
            return

        added = 0
        for candidate in candidates:
            if all(
                candidate.end <= s.start or candidate.start >= s.end for s in r.spans
            ):
                r.add(candidate)
                added += 1
        summary = (
            f"{added} of {len(candidates)} matches added"
            if candidates
            else "Analysis complete · Zero matches"
        )
        self.source = f"{mode} · {summary}"

    def repeats(self, indices, link):
        r = self.review
        if (
            not isinstance(indices, list)
            or not indices
            or any(type(i) is not int or not 0 <= i < len(r.spans) for i in indices)
        ):
            raise ValueError("Select span rows first.")
        indices = sorted(set(indices))
        spans = [r.spans[i] for i in indices]
        group = None
        if link:
            if len(spans) < 2 or len({s.label for s in spans}) != 1:
                raise ValueError("Select at least two spans with the same label.")
            group = max((s.group or 0 for s in r.spans), default=0) + 1
        for index, span in zip(indices, spans, strict=True):
            r.edit(index, replace(span, group=group))

    def apply(self, data):
        action = data["action"]
        if action == "state":
            return self.snapshot()
        if data.get("revision") != self.revision:
            raise ValueError("The review changed. Use the refreshed document.")
        r = self.review
        if action == "export":
            return r.export().encode("utf-8")
        if action == "evaluate":
            preview = r.preview()
            model = self.get_model()
            return {
                side: [
                    {"label": label, "text": value, "count": count}
                    for (label, value), count in sorted(fields(model, text).items())
                ]
                for side, text in (("before", r.text), ("after", preview))
            }
        if action == "demo":
            row, predictions = fixtures("demo")[0]
            self.review = Review(row["text"], predictions, r.policy)
            self.source = "Cached fictional fixture predictions · illustrative, not E15 results"
            self.pasted = False
        elif action == "document":
            self.review = Review(data["text"], policy=r.policy)
            self.source = "Local text · Manual review (analysis not run)"
            self.pasted = True
        elif action == "analyze":
            self.analyze()
        elif action == "policy":
            r.set_policy(data["policy"])
        elif action == "add":
            r.add(browser_span(r.text, data["selection"], data["label"]))
        elif action in ("edit", "remove"):
            index = data["index"]
            if type(index) is not int or not 0 <= index < len(r.spans):
                raise ValueError("No such span.")
            if action == "remove":
                r.remove(index)
            else:
                old = r.spans[index]
                span = (
                    browser_span(r.text, data["selection"], data["label"])
                    if "selection" in data
                    else replace(old, label=data["label"])
                )
                if (span.start, span.end, span.label) == (
                    old.start,
                    old.end,
                    old.label,
                ):
                    span = replace(span, group=old.group)
                r.edit(index, span)
        elif action in ("link", "unlink"):
            self.repeats(data["indices"], action == "link")
        elif action == "approve":
            if data.get("confirmed") is not True or not r.text:
                raise ValueError(
                    "Confirm that you reviewed the original and the preview."
                )
            r.approve()
        else:
            raise ValueError("Unknown action.")
        self.revision += 1
        return self.snapshot()


class Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, session, **kwargs):
        self.session = session
        super().__init__(*args, **kwargs)

    def log_message(self, *_):
        # Source text and payloads stay out of server logs.
        pass

    def local(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def send_payload(self, status, mime, payload, download=False):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
        )
        if download:
            self.send_header(
                "Content-Disposition", 'attachment; filename="protected.txt"'
            )
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if not self.local() or self.path not in ASSETS:
            self.send_error(404)
            return
        name, mime = ASSETS[self.path]
        self.send_payload(200, mime, (WEB / name).read_bytes())

    def do_POST(self):
        origin = self.headers.get("Origin")
        if (
            not self.local()
            or self.path != "/review"
            or origin not in (None, f"http://{self.headers.get('Host')}")
            or self.headers.get("X-AmanAI-Review") != "1"
            or self.headers.get_content_type() != "application/json"
        ):
            self.send_error(403)
            return
        with self.session.lock:
            status, result = self.apply_request()
        if isinstance(result, bytes):
            self.send_payload(status, "text/plain", result, download=True)
        else:
            self.send_payload(
                status, "application/json", json.dumps(result).encode("utf-8")
            )

    def apply_request(self):
        status = 200
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16 * 1024 * 1024:
                raise ValueError("Invalid request size.")
            result = self.session.apply(json.loads(self.rfile.read(length)))
        except PermissionError as exc:
            status, result = 409, {"error": str(exc), "state": self.session.snapshot()}
        except (KeyError, TypeError, json.JSONDecodeError):
            status, result = 400, {"error": "Invalid review request."}
        except ValueError as exc:
            status, result = 400, {"error": str(exc), "state": self.session.snapshot()}
        except FileNotFoundError:
            status, result = 503, {"error": "The local E15 assets are unavailable."}
        return status, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(
        ("127.0.0.1", args.port), partial(Handler, session=Session())
    ) as server:
        print(f"AmanAI Phase 5 · http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
