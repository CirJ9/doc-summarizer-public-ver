import io

import pytest

import app as app_module
import llm

from conftest import FAKE_ANALYSIS, make_docx


# ---------------------------------------------------------------- health
def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok", "model": llm.MODEL}


def test_root_is_health(client):
    assert client.get("/").get_json()["status"] == "ok"


def test_unknown_route_is_json_404(client):
    r = client.get("/api/nope")
    assert r.status_code == 404
    assert "error" in r.get_json()


# ---------------------------------------------------------------- CORS
def test_cors_allowed_origin(client):
    r = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert r.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
    assert "Authorization" in r.headers["Access-Control-Allow-Headers"]


def test_cors_other_origin_blocked(client):
    r = client.get("/api/health", headers={"Origin": "https://evil.example.com"})
    assert "Access-Control-Allow-Origin" not in r.headers


def test_cors_preflight(client):
    r = client.options(
        "/api/analyze",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        },
    )
    assert r.status_code == 200
    assert r.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
    assert "POST" in r.headers["Access-Control-Allow-Methods"]


# ---------------------------------------------------------------- auth
def test_analyze_requires_login(secured_client):
    r = secured_client.post("/api/analyze", json={"text": "x" * 50})
    assert r.status_code == 401
    assert r.get_json()["error"] == "Please sign in first."


def test_ask_requires_login(secured_client):
    r = secured_client.post("/api/ask", json={"text": "doc", "question": "q"})
    assert r.status_code == 401


def test_bad_token_rejected(secured_client):
    r = secured_client.post(
        "/api/analyze", json={"text": "x" * 50}, headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert r.status_code == 401
    assert "session has expired" in r.get_json()["error"]


def test_valid_token_accepted(secured_client, monkeypatch):
    import auth

    seen = {}

    def fake_verify(token, request, audience):
        seen.update(token=token, audience=audience)
        return {"sub": "user-123"}

    monkeypatch.setattr(auth.id_token, "verify_firebase_token", fake_verify)
    r = secured_client.post(
        "/api/analyze", json={"text": "x" * 50}, headers={"Authorization": "Bearer good-token"}
    )
    assert r.status_code == 200
    assert seen == {"token": "good-token", "audience": auth.FIREBASE_PROJECT_ID}


def test_token_without_subject_rejected(secured_client, monkeypatch):
    import auth

    monkeypatch.setattr(auth.id_token, "verify_firebase_token", lambda *a, **k: {})
    r = secured_client.post("/api/analyze", json={"text": "x" * 50}, headers={"Authorization": "Bearer t"})
    assert r.status_code == 401
    assert r.get_json()["error"] == "Invalid sign-in token."


# ---------------------------------------------------------------- /api/analyze
def test_analyze_pasted_text(client):
    r = client.post("/api/analyze", json={"text": "Photosynthesis is how plants make food.", "title": "Bio notes"})
    assert r.status_code == 200
    body = r.get_json()
    assert body["title"] == FAKE_ANALYSIS["title"]
    assert body["fileName"] == "Bio notes"
    assert body["fileType"] == "text"
    assert body["summary"] == FAKE_ANALYSIS["summary"]
    assert body["takeaways"] == FAKE_ANALYSIS["takeaways"]
    assert body["questions"] == FAKE_ANALYSIS["questions"]
    assert body["truncated"] is False
    assert body["charCount"] == len(body["text"])


def test_analyze_pasted_text_default_title(client):
    body = client.post("/api/analyze", json={"text": "x" * 30}).get_json()
    assert body["fileName"] == "Pasted text"


def test_analyze_short_text_rejected(client):
    r = client.post("/api/analyze", json={"text": "too short"})
    assert r.status_code == 400
    assert "at least 20 characters" in r.get_json()["error"]


def test_analyze_uses_filename_when_ai_title_empty(client, monkeypatch):
    monkeypatch.setattr(llm, "analyze_document", lambda t: {**FAKE_ANALYSIS, "title": ""})
    body = client.post("/api/analyze", json={"text": "x" * 30, "title": "My title"}).get_json()
    assert body["title"] == "My title"


def test_analyze_file_upload(client):
    data = {"file": (io.BytesIO(make_docx(["Hello from Word"])), "lesson.docx")}
    r = client.post("/api/analyze", data=data, content_type="multipart/form-data")
    assert r.status_code == 200
    body = r.get_json()
    assert body["fileName"] == "lesson.docx"
    assert body["fileType"] == "docx"
    assert "Hello from Word" in body["text"]


def test_analyze_unsupported_file(client):
    data = {"file": (io.BytesIO(b"\x89PNG"), "photo.png")}
    r = client.post("/api/analyze", data=data, content_type="multipart/form-data")
    assert r.status_code == 400
    assert "Unsupported file type" in r.get_json()["error"]


def test_analyze_truncates_long_text(client, monkeypatch):
    monkeypatch.setattr(app_module, "MAX_DOC_CHARS", 100)
    seen = {}
    monkeypatch.setattr(llm, "analyze_document", lambda t: seen.setdefault("text", t) and dict(FAKE_ANALYSIS))
    body = client.post("/api/analyze", json={"text": "a" * 500}).get_json()
    assert body["truncated"] is True
    assert body["charCount"] == 100
    assert len(seen["text"]) == 100  # the AI only sees the trimmed text


def test_upload_too_large(client, monkeypatch):
    monkeypatch.setitem(app_module.app.config, "MAX_CONTENT_LENGTH", 1024)
    data = {"file": (io.BytesIO(b"a" * 5000), "big.txt")}
    r = client.post("/api/analyze", data=data, content_type="multipart/form-data")
    assert r.status_code == 413
    assert "too large" in r.get_json()["error"]


# ---------------------------------------------------------------- /api/ask
def test_ask(client):
    r = client.post("/api/ask", json={"text": "Doc text", "question": "What is it?", "history": []})
    assert r.status_code == 200
    assert r.get_json() == {"answer": "Answer to: What is it?"}


@pytest.mark.parametrize(
    "payload,message",
    [
        ({"question": "q"}, "No document text"),
        ({"text": "doc"}, "type a question"),
        ({"text": "doc", "question": "q" * 2001}, "too long"),
    ],
)
def test_ask_validation(client, payload, message):
    r = client.post("/api/ask", json=payload)
    assert r.status_code == 400
    assert message in r.get_json()["error"]


def test_ask_bad_history_ignored(client, monkeypatch):
    seen = {}
    monkeypatch.setattr(llm, "answer_question", lambda t, q, h: seen.setdefault("h", h) or "ok")
    client.post("/api/ask", json={"text": "doc", "question": "q", "history": "not a list"})
    assert seen["h"] == []


# ---------------------------------------------------------------- AI errors -> friendly messages
@pytest.mark.parametrize(
    "exc,status,message",
    [
        (llm.AIKeyError("bad key"), 502, "Gemini API key is missing or invalid"),
        (llm.AIRateLimitError("429"), 503, "free daily limit"),
        (llm.AIBlockedError("SAFETY"), 422, "declined to process"),
        (llm.AIError("500"), 502, "AI service returned an error"),
        (RuntimeError("boom"), 500, "Something went wrong"),
    ],
)
def test_ai_errors_are_friendly(client, monkeypatch, exc, status, message):
    def fail(*_a, **_k):
        raise exc

    monkeypatch.setattr(llm, "answer_question", fail)
    r = client.post("/api/ask", json={"text": "doc", "question": "q"})
    assert r.status_code == status
    assert message in r.get_json()["error"]
