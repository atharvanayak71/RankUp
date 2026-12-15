"""Argon2id password hashing and password policy validation for RankUp."""

from pathlib import Path

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import status

from app.core.errors import AppError

# Explicit Argon2id parameters (at/above OWASP Password Storage Cheat Sheet minimums:
# OWASP minimum is >=19 MiB with t=2 / >=46 MiB with t=1, p=1. We use 64 MiB, t=3, p=1
# to exceed minimums while keeping per-login memory bounded on free-tier instances).
ARGON2_TIME_COST = 3
ARGON2_MEMORY_COST = 65536  # 64 MiB in KiB
ARGON2_PARALLELISM = 1
ARGON2_HASH_LEN = 32
ARGON2_SALT_LEN = 16

_PASSWORD_HASHER = PasswordHasher(
    time_cost=ARGON2_TIME_COST,
    memory_cost=ARGON2_MEMORY_COST,
    parallelism=ARGON2_PARALLELISM,
    hash_len=ARGON2_HASH_LEN,
    salt_len=ARGON2_SALT_LEN,
    type=Type.ID,
)

# Precomputed at import time so unknown/inactive/deleted logins run the exact same Argon2id work.
_DUMMY_PASSWORD_HASH = _PASSWORD_HASHER.hash("rankup-dummy-timing-equalization-password")

_DENYLIST_PATH = Path(__file__).resolve().with_name("common_passwords_200.txt")
COMMON_PASSWORDS: frozenset[str] = frozenset(
    line.strip().lower()
    for line in _DENYLIST_PATH.read_text(encoding="utf-8").splitlines()
    if line.strip()
)

PASSWORD_MIN_LENGTH = 10
PASSWORD_MAX_LENGTH = 128


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _PASSWORD_HASHER.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash."""
    try:
        return _PASSWORD_HASHER.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def verify_dummy_password(password: str) -> None:
    """Execute Argon2id verification against a dummy hash to equalize login timing."""
    verify_password(_DUMMY_PASSWORD_HASH, password)


def needs_password_rehash(password_hash: str) -> bool:
    """Return True if the stored hash uses outdated Argon2id parameters."""
    try:
        return _PASSWORD_HASHER.check_needs_rehash(password_hash)
    except InvalidHashError:
        return False


def validate_password_policy(
    password: str,
    *,
    username: str | None = None,
    email: str | None = None,
) -> None:
    """Enforce RankUp password policy (10-128 chars, denylist, no username/email local part)."""
    if len(password) < PASSWORD_MIN_LENGTH or len(password) > PASSWORD_MAX_LENGTH:
        raise AppError(
            code="VALIDATION_ERROR",
            message=f"Password must be between {PASSWORD_MIN_LENGTH} and {PASSWORD_MAX_LENGTH} characters.",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    lowered = password.lower()
    if lowered in COMMON_PASSWORDS:
        raise AppError(
            code="VALIDATION_ERROR",
            message="Password is too common. Please choose a stronger password.",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    if username:
        cleaned_username = username.strip().lower()
        if len(cleaned_username) >= 3 and cleaned_username in lowered:
            raise AppError(
                code="VALIDATION_ERROR",
                message="Password must not contain your username.",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )

    if email and "@" in email:
        local_part = email.strip().split("@", 1)[0].lower()
        if len(local_part) >= 2 and local_part in lowered:
            raise AppError(
                code="VALIDATION_ERROR",
                message="Password must not contain your email name.",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )
