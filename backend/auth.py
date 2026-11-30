"""
Firebase login check.

The React app sends the signed-in user's Firebase ID token in the
Authorization header. We verify it against Google's public keys, so only
logged-in users of YOUR Firebase project can use the Gemini-powered endpoints.
No service-account file is needed for this.
"""
import os
from functools import wraps

from flask import g, jsonify, request
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

FIREBASE_PROJECT_ID = os.environ.get("FIREBASE_PROJECT_ID", "")

# Only for local testing without Firebase. Never set this on Render.
AUTH_DISABLED = os.environ.get("AUTH_DISABLED", "").lower() == "true"

_google_request = google_requests.Request()


def require_auth(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if AUTH_DISABLED:
            g.uid = "local-test-user"
            return view(*args, **kwargs)

        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify(error="Please sign in first."), 401

        token = header.split(" ", 1)[1]
        try:
            claims = id_token.verify_firebase_token(
                token, _google_request, audience=FIREBASE_PROJECT_ID
            )
        except Exception:
            return jsonify(error="Your session has expired. Please sign in again."), 401

        if not claims or not claims.get("sub"):
            return jsonify(error="Invalid sign-in token."), 401

        g.uid = claims["sub"]
        return view(*args, **kwargs)

    return wrapper
