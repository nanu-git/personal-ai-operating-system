
import sqlite3
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from core.config import settings
from database.user_db import user_database


# Use Argon2 for secure password hashing.
password_hash = PasswordHash.recommended()

# JWT signing algorithm.
ALGORITHM = "HS256"


class UserAlreadyExistsError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


def hash_password(password):
    """Hash a password using Argon2."""
    return password_hash.hash(password)


def verify_password(plain_password, hashed_password):
    """Verify a password against its stored hash."""
    return password_hash.verify(
        plain_password,
        hashed_password
    )


def register_user(email, password):
    """Register a new user account."""

    email = email.strip().lower()

    if not email or "@" not in email:
        raise ValueError("A valid email address is required.")

    if not isinstance(password, str) or len(password) < 8:
        raise ValueError(
            "Password must contain at least 8 characters."
        )

    # Prevent duplicate email registration.
    if user_database.get_user_by_email(email):
        raise UserAlreadyExistsError(
            "An account with this email already exists."
        )

    hashed_password = hash_password(password)

    try:
        user = user_database.create_user(
            email=email,
            password_hash=hashed_password
        )
    except sqlite3.IntegrityError:
        # Protect against simultaneous duplicate registrations.
        raise UserAlreadyExistsError(
            "An account with this email already exists."
        ) from None

    # Never return the password hash to the caller.
    return {
        "user_id": user["user_id"],
        "email": user["email"],
        "created_at": user["created_at"]
    }


def authenticate_user(email, password):
    """Verify user login credentials."""

    email = email.strip().lower()

    user = user_database.get_user_by_email(email)

    if user is None or not user["is_active"]:
        raise InvalidCredentialsError(
            "Invalid email or password."
        )

    if not verify_password(
        password,
        user["password_hash"]
    ):
        raise InvalidCredentialsError(
            "Invalid email or password."
        )

    return {
        "user_id": user["user_id"],
        "email": user["email"],
        "created_at": user["created_at"]
    }


def create_access_token(user_id):
    """Generate a signed JWT access token."""

    now = datetime.now(timezone.utc)

    expiration = now + timedelta(
        minutes=settings.access_token_expire_minutes
    )

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expiration
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=ALGORITHM
    )

    return token
