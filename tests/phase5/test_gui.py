import json
from http.client import HTTPResponse
from io import BytesIO
from types import SimpleNamespace

import pytest

from src.phase5.gui import Handler, Session, browser_span
from src.phase5.review import Span


class MemoryConnection:
    """Run the HTTP handler and parse its response without a listening socket."""

    def __init__(self, request):
        self.request = BytesIO(request)
        self.response = BytesIO()

    def makefile(self, *_):
        return self.request

    def sendall(self, data):
        self.response.write(data)


def test_browser_offsets_use_original_code_points():
    text = "👩‍💻\r\nآمال"
    assert browser_span(
        text, {"start": 5, "end": 10, "text": "\nآمال"}, "PERSON"
    ) == Span(3, 9, "PERSON")
    with pytest.raises(ValueError, match="splits a Unicode"):
        browser_span(text, {"start": 1, "end": 5, "text": "👩‍💻"}, "PERSON")
    with pytest.raises(ValueError, match="does not match"):
        browser_span(text, {"start": 6, "end": 10, "text": "أحمد"}, "PERSON")


@pytest.fixture
def review_http():
    session = Session()
    server = SimpleNamespace(server_port=8765)
    revision = 0

    def exchange(method, path, body=b""):
        request = (
            f"{method} {path} HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n"
            "Origin: http://127.0.0.1:8765\r\nX-AmanAI-Review: 1\r\n"
            f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n"
        )
        socket = MemoryConnection(request.encode("ascii") + body)
        Handler(socket, ("127.0.0.1", 0), server, session=session)
        response = HTTPResponse(
            SimpleNamespace(makefile=lambda *_: BytesIO(socket.response.getvalue()))
        )
        response.begin()
        return response, response.read()

    def post(action, status=200, **args):
        nonlocal revision
        payload = {"action": action, "revision": revision, **args}
        response, raw = exchange("POST", "/review", json.dumps(payload).encode())
        assert response.status == status, raw
        if action == "export" and status == 200:
            assert response.getheader("Content-Type") == "text/plain; charset=utf-8"
            assert (
                response.getheader("Content-Disposition")
                == 'attachment; filename="protected.txt"'
            )
            return raw.decode("utf-8")
        result = json.loads(raw)
        revision = result.get(
            "revision", result.get("state", {}).get("revision", revision)
        )
        return result

    return session, exchange, post


def select(text, value, start=0):
    a = text.index(value, start)
    return {
        "start": len(text[:a].encode("utf-16-le")) // 2,
        "end": len(text[: a + len(value)].encode("utf-16-le")) // 2,
        "text": value,
    }


def test_gui_http_review_workflow(review_http):
    _, exchange, post = review_http

    def approve():
        assert post("approve", confirmed=True)["approved"]

    for path in ("/", "/app.js", "/style.css"):
        response, body = exchange("GET", path)
        assert response.status == 200 and body
    cached = post("demo")
    assert "Cached E15" in cached["source"]
    assert [s["label"] for s in cached["spans"]] == ["PERSON"]
    card = "2843  2674  7435  2337"
    assert card in cached["preview"]
    approve()
    corrected = post("add", selection=select(cached["text"], card), label="CARD_NUMBER")
    assert "[CARD_1]" in corrected["preview"] and card not in corrected["preview"]
    post("export", 409)
    approve()
    assert post("export") == corrected["preview"]

    text = "👩‍💻 اسم العميل: آمال. ثم أكدت آمال أن راتبها 45000 DZD. Solde : 9000 DA."
    assert not post("document", text=text)["approved"]
    post("export", 409)
    for start in (0, text.index("آمال") + 1):
        selected = select(text, "آمال", start)
        state = post("add", selection=selected, label="PERSON")
        assert state["spans"][-1]["start"] == text.index("آمال", start)
    for value in ("45000 DZD", "9000 DA"):
        post("add", selection=select(text, value), label="BALANCE")
    assert "[PERSON_2]" in post("state")["preview"]

    approve()
    linked = post("link", indices=[0, 1])
    assert linked["preview"].count("[PERSON_1]") == 2
    post("export", 409)
    approve()
    assert "[PERSON_2]" in post("unlink", indices=[0])["preview"]
    post("export", 409)
    approve()
    post("edit", index=0, label="ADDRESS", selection=select(text, "العميل: آمال"))
    post("export", 409)
    approve()
    post("remove", index=0)
    post("export", 409)
    post("add", selection=select(text, "آمال"), label="PERSON")
    post("link", indices=[0, 3])
    assert post("evaluate")["before"]
    assert post("evaluate")["after"] == []
    approve()
    full = post("export")
    assert (
        full
        == "👩‍💻 اسم العميل: [PERSON_1]. ثم أكدت [PERSON_1] أن راتبها [BALANCE_1]. Solde : [BALANCE_2]."
    )

    assert post("policy", policy="complaint")["preview"] == full
    post("export", 409)
    approve()
    financial = post("policy", policy="financial")
    post("export", 409)
    assert "45000 DZD" in financial["preview"] and "آمال" not in financial["preview"]
    assert {row["text"] for row in post("evaluate")["after"]} == {
        "45000 DZD",
        "9000 DA",
    }
    approve()
    assert post("export") == financial["preview"]
    post("export", 400, revision=financial["revision"] - 1)


def test_pasted_arabic_complaint(review_http, monkeypatch):
    _, exchange, post = review_http

    def missing_checkpoint(*_):
        raise FileNotFoundError("No local GLiNER checkpoint")

    monkeypatch.setattr("src.phase5.gui.system", missing_checkpoint)
    card = "1234 5678 9012 3456"
    complaint = (
        "📮 شكوى إلى بريد الجزائر\n"
        "الاسم: أمينة بن سالم\n"
        "العنوان: 12 شارع الياسمين، الجزائر\n"
        "الهاتف: 0550 12 34 56\n"
        "حسابي البريدي CCP: 12345678 مفتاح 42\n"
        f"رقم بطاقة الذهبية: {card}\n"
        "أرجو مراجعة الخصم."
    )
    _, page = exchange("GET", "/")
    assert b'id="analyze"' in page
    assert "Original text — no masking applied".encode() in page
    before = post("document", text=complaint)
    assert before["can_analyze"] and "analysis not run" in before["source"]
    assert before["policy"] == "full"
    assert (
        before["preview"] == complaint and before["unmasked"] and before["spans"] == []
    )

    post("approve", confirmed=False, status=400)
    post("approve", confirmed=True)
    manual = post("add", selection=select(complaint, card), label="CARD_NUMBER")
    expected = complaint.replace(card, "[CARD_1]")
    assert manual["preview"] == expected and not manual["unmasked"]
    assert manual["spans"][0]["start"] == complaint.index(card)
    post("export", 409)
    post("approve", confirmed=True)
    exported = post("export")
    assert exported == expected and card not in exported

    automatic = post("analyze")
    assert "CPU fallback (GLiNER unavailable)" in automatic["source"]
    assert {(span["label"], span["text"]) for span in automatic["spans"]} >= {
        ("PERSON", "أمينة بن سالم"),
        ("ADDRESS", "12 شارع الياسمين"),
        ("PHONE", "0550 12 34 56"),
        ("CCP", "12345678 مفتاح 42"),
        ("CARD_NUMBER", card),
    }
    assert automatic["preview"].count("[CARD_1]") == 1
    for value in (
        "أمينة بن سالم",
        "12 شارع الياسمين",
        "0550 12 34 56",
        "12345678 مفتاح 42",
    ):
        assert value not in automatic["preview"]
    post("export", 409)
    assert post("remove", index=0)["preview"].count(card) == 1

    post("document", text="يرجى مراجعة الطلب.")
    empty = post("analyze")
    assert empty["unmasked"] and "Zero matches" in empty["source"]

    monkeypatch.setattr(Session, "get_model", missing_checkpoint)
    unavailable = post("analyze")
    assert unavailable["unmasked"] and "Detection unavailable" in unavailable["source"]
    assert "Zero matches" not in unavailable["source"]
