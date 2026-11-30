"""
Document Summarizer & Q&A - Flask backend.

Endpoints
  GET  /api/health    -> quick "I'm awake" check (used to warm up Render)
  POST /api/analyze   -> upload a file (or pasted text), get summary + takeaways + questions
  POST /api/ask       -> ask a question about a document's text
"""
import logging
import os

from dotenv import load_dotenv

load_dotenv()  # reads backend/.env when running locally; Render uses its own env vars

from flask import Flask, jsonify, request  # noqa: E402

import llm  # noqa: E402
from auth import require_auth  # noqa: E402
from extractors import ExtractionError, extract_text  # noqa: E402

# About 50,000 tokens. Keeps cost and response time low for a class demo.
MAX_DOC_CHARS = int(os.environ.get("MAX_DOC_CHARS", "200000"))
MAX_QUESTION_CHARS = 2000
MAX_UPLOAD_MB = 15

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("doc-summarizer")

# ---------------------------------------------------------------------------
# CORS: only your own frontend may call this API from a browser.
# ALLOWED_ORIGINS is a comma-separated list, e.g.
#   https://your-project.web.app,https://your-project.firebaseapp.com,http://localhost:5173
# ---------------------------------------------------------------------------
ALLOWED_ORIGINS = {
    origin.strip().rstrip("/")
    for origin in os.environ.get("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
}


@app.after_request
def add_cors_headers(response):
    origin = request.headers.get("Origin", "")
    if origin in ALLOWED_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Vary"] = "Origin"
        response.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response.headers["Access-Control-Max-Age"] = "3600"
    return response


@app.before_request
def handle_preflight():
    if request.method == "OPTIONS":
        return app.make_default_options_response()


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/")
@app.get("/api/health")
def health():
    return jsonify(status="ok", model=llm.MODEL)


def _limit_text(text: str) -> tuple[str, bool]:
    if len(text) > MAX_DOC_CHARS:
        return text[:MAX_DOC_CHARS], True
    return text, False


@app.post("/api/analyze")
@require_auth
def analyze():
    uploaded = request.files.get("file")

    if uploaded and uploaded.filename:
        file_name = uploaded.filename
        file_type = os.path.splitext(file_name)[1].lower().lstrip(".") or "txt"
        text = extract_text(file_name, uploaded.read())
    else:
        payload = request.get_json(silent=True) or request.form
        text = (payload.get("text") or "").strip()
        file_name = (payload.get("title") or "").strip() or "Pasted text"
        file_type = "text"
        if len(text) < 20:
            return jsonify(error="Please paste a longer piece of text (at least 20 characters)."), 400

    text, truncated = _limit_text(text)
    log.info("analyze: %s (%d chars, truncated=%s)", file_name, len(text), truncated)

    result = llm.analyze_document(text)

    return jsonify(
        title=result["title"] or file_name,
        fileName=file_name,
        fileType=file_type,
        text=text,
        charCount=len(text),
        truncated=truncated,
        summary=result["summary"],
        takeaways=result["takeaways"],
        questions=result["questions"],
    )


@app.post("/api/ask")
@require_auth
def ask():
    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()
    question = (payload.get("question") or "").strip()
    history = payload.get("history") or []

    if not text:
        return jsonify(error="No document text was sent."), 400
    if not question:
        return jsonify(error="Please type a question."), 400
    if len(question) > MAX_QUESTION_CHARS:
        return jsonify(error="That question is too long."), 400
    if not isinstance(history, list):
        history = []

    text, _ = _limit_text(text)
    answer = llm.answer_question(text, question, history)
    return jsonify(answer=answer)


# ---------------------------------------------------------------------------
# Friendly error messages
# ---------------------------------------------------------------------------
@app.errorhandler(ExtractionError)
def on_extraction_error(exc):
    return jsonify(error=str(exc)), 400


@app.errorhandler(413)
def on_too_large(_exc):
    return jsonify(error=f"File is too large. The limit is {MAX_UPLOAD_MB} MB."), 413


@app.errorhandler(llm.AIKeyError)
def on_ai_key(exc):
    log.error("Gemini API key problem: %s", exc)
    return jsonify(error="The server's Gemini API key is missing or invalid. Check GEMINI_API_KEY on Render."), 502


@app.errorhandler(llm.AIRateLimitError)
def on_ai_rate_limit(_exc):
    return jsonify(
        error="The AI service is busy or the free daily limit was reached. Please wait a minute and try again."
    ), 503


@app.errorhandler(llm.AIBlockedError)
def on_ai_blocked(_exc):
    return jsonify(error="The AI declined to process this content. Try a different document or question."), 422


@app.errorhandler(llm.AIError)
def on_ai_error(exc):
    log.exception("Gemini error: %s", exc)
    return jsonify(error="The AI service returned an error. Please try again."), 502


@app.errorhandler(Exception)
def on_unexpected(exc):
    # Let Flask's own HTTP errors (404, 405 ...) pass through normally.
    from werkzeug.exceptions import HTTPException

    if isinstance(exc, HTTPException):
        return jsonify(error=exc.description), exc.code
    log.exception("Unexpected error")
    return jsonify(error="Something went wrong on the server."), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
