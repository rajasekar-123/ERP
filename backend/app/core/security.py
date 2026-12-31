import hashlib
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import get_settings
from app.core.exceptions import Unauthorized

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, password)
    except (VerificationError, InvalidHashError):
        return False


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _encode(claims: dict, ttl: timedelta, token_type: str) -> tuple[str, str, datetime]:
    s = get_settings()
    now = datetime.now(timezone.utc)
    jti = uuid.uuid4().hex
    exp = now + ttl
    payload = {**claims, "type": token_type, "jti": jti, "iat": now, "exp": exp}
    return jwt.encode(payload, s.secret_key, algorithm=s.jwt_algorithm), jti, exp


def create_access_token(user_id: str, company_id: str) -> str:
    s = get_settings()
    return _encode({"sub": user_id, "cid": company_id}, timedelta(minutes=s.access_token_minutes), "access")[0]


def create_refresh_token(user_id: str, company_id: str, family: str) -> tuple[str, str, datetime]:
    s = get_settings()
    return _encode(
        {"sub": user_id, "cid": company_id, "fam": family}, timedelta(days=s.refresh_token_days), "refresh"
    )


def decode_token(token: str, expected_type: str) -> dict:
    s = get_settings()
    try:
        data = jwt.decode(token, s.secret_key, algorithms=[s.jwt_algorithm])
    except jwt.PyJWTError as e:
        raise Unauthorized("Invalid or expired token") from e
    if data.get("type") != expected_type:
        raise Unauthorized("Wrong token type")
    return data
