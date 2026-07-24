"""Security primitives without framework-specific global state.

Uses PBKDF2-HMAC-SHA256 for password storage and compact HS256 JWT-compatible
access tokens. The implementation is intentionally small, auditable and keeps
runtime dependencies minimal for institutional deployments.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from app.core.config import settings

_ITERATIONS = 310_000


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def hash_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("La contraseña debe tener al menos ocho caracteres")
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return f"pbkdf2_sha256${_ITERATIONS}${_b64url(salt)}${_b64url(digest)}"


def verify_password(plain: str, hashed: str) -> bool:
    try:
        scheme, iterations, salt, expected = hashed.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", plain.encode(), _b64url_decode(salt), int(iterations))
        return hmac.compare_digest(_b64url(digest), expected)
    except (ValueError, TypeError):
        return False


def create_token(subject: str, token_type: str = "access", expires_minutes: int | None = None, session_id: str | None = None) -> str:
    now = datetime.now(timezone.utc)
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes or settings.access_token_expire_minutes)).timestamp()),
        "type": token_type,
        "sid": session_id,
    }
    head = _b64url(json.dumps(header, separators=(",", ":")).encode())
    body = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    signature = hmac.new(settings.secret_key.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{_b64url(signature)}"


def create_access_token(subject: str, session_id: str | None = None) -> str:
    return create_token(subject, "access", settings.access_token_expire_minutes, session_id)


def create_refresh_token(subject: str, session_id: str, expires_minutes: int = 60 * 24 * 30) -> str:
    return create_token(subject, "refresh", expires_minutes, session_id)


def decode_token(token: str, expected_type: str | None = None) -> dict | None:
    try:
        head, body, signature = token.split(".")
        expected = hmac.new(settings.secret_key.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64url_decode(signature)):
            return None
        payload = json.loads(_b64url_decode(body))
        if int(payload.get("exp", 0)) <= int(datetime.now(timezone.utc).timestamp()):
            return None
        if expected_type and payload.get("type", "access") != expected_type:
            return None
        return payload
    except (ValueError, TypeError, json.JSONDecodeError):
        return None


def decode_access_token(token: str) -> str | None:
    payload = decode_token(token, "access")
    return payload.get("sub") if payload else None
