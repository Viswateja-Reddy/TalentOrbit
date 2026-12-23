"""Password hashing, policy validation, and secret redaction tests."""

import pytest

from core.security import (
    hash_password,
    validate_password_policy,
    verify_password,
)
from tests.conftest import TEST_PASSWORD


def test_hash_and_verify_password_with_unique_salts():
    h1 = hash_password(TEST_PASSWORD, rounds=4)
    h2 = hash_password(TEST_PASSWORD, rounds=4)

    assert h1 != TEST_PASSWORD
    assert h1 != h2
    assert verify_password(TEST_PASSWORD, h1) is True
    assert verify_password(TEST_PASSWORD, h2) is True
    assert verify_password("Wrong-Passphrase-2026!", h1) is False


def test_malformed_stored_hash_handled_safely():
    assert verify_password(TEST_PASSWORD, "not-a-valid-bcrypt-hash") is False
    assert verify_password(TEST_PASSWORD, "") is False


def test_password_policy_min_and_max_utf8_bytes():
    with pytest.raises(ValueError, match="blank"):
        validate_password_policy("   ")
    with pytest.raises(ValueError, match="15 characters"):
        validate_password_policy("short-pass")
    with pytest.raises(ValueError, match="72 UTF-8 bytes"):
        validate_password_policy("a" * 73)

    # Multi-byte Unicode within 72 bytes is allowed
    unicode_pw = "é" * 20 + " passphrase"  # 51 bytes, 31 chars
    assert validate_password_policy(unicode_pw) == unicode_pw

    # Multi-byte Unicode exceeding 72 UTF-8 bytes is rejected (no silent truncation)
    too_many_bytes = "é" * 37  # 37 chars, 74 bytes
    with pytest.raises(ValueError, match="72 UTF-8 bytes"):
        validate_password_policy(too_many_bytes)
