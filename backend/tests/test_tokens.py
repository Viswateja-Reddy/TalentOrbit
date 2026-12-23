"""JWT access token validation and claim enforcement tests."""

from datetime import timedelta
import uuid

from jose import jwt
import pytest

from core.config import settings
from core.security import (
    TokenValidationError,
    create_access_token,
    create_refresh_token,
    decode_access_token,
)


def test_valid_access_token_decodes_expected_claims():
    uid, sid = uuid.uuid4(), uuid.uuid4()
    token, jti, expires_in = create_access_token(uid, sid)
    payload = decode_access_token(token)

    assert payload["sub"] == str(uid)
    assert payload["sid"] == str(sid)
    assert payload["jti"] == jti
    assert payload["token_type"] == "access"
    assert payload["iss"] == settings.JWT_ISSUER
    assert payload["aud"] == settings.JWT_ACCESS_AUDIENCE
    assert expires_in == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60


def test_expired_and_wrong_type_and_bad_signature_rejected():
    uid, sid = uuid.uuid4(), uuid.uuid4()

    expired, _, _ = create_access_token(uid, sid, expires_delta=timedelta(seconds=-5))
    with pytest.raises(TokenValidationError):
        decode_access_token(expired)

    refresh_tok, _, _ = create_refresh_token(uid, sid)
    with pytest.raises(TokenValidationError):
        decode_access_token(refresh_tok)

    wrong_sig = jwt.encode(
        {
            "sub": str(uid),
            "sid": str(sid),
            "jti": str(uuid.uuid4()),
            "token_type": "access",
            "iat": 1700000000,
            "exp": 1999999999,
            "iss": settings.JWT_ISSUER,
            "aud": settings.JWT_ACCESS_AUDIENCE,
        },
        "wrong-signing-secret-key-at-least-32-chars",
        algorithm="HS256",
    )
    with pytest.raises(TokenValidationError):
        decode_access_token(wrong_sig)

    wrong_aud = jwt.encode(
        {
            "sub": str(uid),
            "sid": str(sid),
            "jti": str(uuid.uuid4()),
            "token_type": "access",
            "iat": 1700000000,
            "exp": 1999999999,
            "iss": settings.JWT_ISSUER,
            "aud": "other-audience",
        },
        settings.JWT_ACCESS_SECRET_KEY,
        algorithm="HS256",
    )
    with pytest.raises(TokenValidationError):
        decode_access_token(wrong_aud)

    with pytest.raises(TokenValidationError):
        decode_access_token("not-a-jwt")
