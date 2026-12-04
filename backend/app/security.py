"""Password hashing and compact HS256 bearer tokens, implemented with stdlib primitives."""

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User

PASSWORD_ITERATIONS = 310_000
_DEV_JWT_SECRET = "local-development-secret-change-before-deploy"


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${_b64encode(salt)}${_b64encode(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt_text, digest_text = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        salt = _b64decode(salt_text)
        expected = _b64decode(digest_text)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _secret() -> bytes:
    secret = settings.JWT_SECRET
    if not secret and settings.ENVIRONMENT != "production":
        secret = _DEV_JWT_SECRET
    if len(secret) < 32:
        raise HTTPException(status_code=503, detail="Authentication signing secret is not configured")
    return secret.encode("utf-8")


def create_access_token(user_id: str, now: int | None = None) -> str:
    issued_at = int(time.time()) if now is None else now
    claims = {
        "sub": user_id,
        "iat": issued_at,
        "exp": issued_at + max(1, settings.ACCESS_TOKEN_EXPIRE_MINUTES) * 60,
    }
    header = {"alg": "HS256", "typ": "JWT"}
    message = f"{_b64encode(json.dumps(header, separators=(',', ':')).encode())}.{_b64encode(json.dumps(claims, separators=(',', ':')).encode())}"
    signature = hmac.new(_secret(), message.encode("ascii"), hashlib.sha256).digest()
    return f"{message}.{_b64encode(signature)}"


def decode_access_token(token: str, now: int | None = None) -> dict[str, Any]:
    try:
        header_part, claims_part, signature_part = token.split(".", 2)
        message = f"{header_part}.{claims_part}"
        signature = _b64decode(signature_part)
        expected = hmac.new(_secret(), message.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError("bad signature")
        header = json.loads(_b64decode(header_part))
        claims = json.loads(_b64decode(claims_part))
        current_time = int(time.time()) if now is None else now
        if header != {"alg": "HS256", "typ": "JWT"}:
            raise ValueError("unexpected token header")
        if not isinstance(claims.get("sub"), str) or int(claims.get("exp", 0)) <= current_time:
            raise ValueError("expired or invalid token")
        if int(claims.get("iat", current_time + 1)) > current_time:
            raise ValueError("token issued in the future")
        return claims
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired access token") from exc


def get_current_user(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> User:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=401, detail="Bearer access token required", headers={"WWW-Authenticate": "Bearer"}
        )
    claims = decode_access_token(token)
    user = db.query(User).filter(User.id == claims["sub"]).first()
    if not user:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    return user


def _github_fernet() -> Fernet:
    key = settings.GITHUB_TOKEN_ENCRYPTION_KEY
    if not key:
        raise HTTPException(status_code=503, detail="GitHub token encryption is not configured")
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise HTTPException(status_code=503, detail="GitHub token encryption key is invalid") from exc


def encrypt_github_token(token: str) -> str:
    return _github_fernet().encrypt(token.encode("utf-8")).decode("ascii")


def decrypt_github_token(ciphertext: str) -> str:
    try:
        return _github_fernet().decrypt(ciphertext.encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeDecodeError, UnicodeEncodeError) as exc:
        raise RuntimeError("Stored GitHub credential cannot be decrypted") from exc


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
