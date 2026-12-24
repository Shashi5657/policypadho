"""Users, sign-in sessions and favourites."""

import secrets
from uuid import UUID

import psycopg
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from .errors import UserFacingError
from .settings import SESSION_DAYS
from .store import connect, hash_token

_hasher = PasswordHasher()
# Checked when the email is unknown, so both cases take equally long and reveal nothing.
_NOBODY = _hasher.hash(secrets.token_urlsafe(16))


class AccountError(UserFacingError):
    pass


def sign_up(email: str, password: str) -> UUID:
    try:
        with connect() as conn:
            return conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (%s, %s) RETURNING id",
                (email.lower(), _hasher.hash(password)),
            ).fetchone()["id"]
    except psycopg.errors.UniqueViolation:
        raise AccountError("An account with this email already exists. Sign in instead.") from None


def sign_in(email: str, password: str) -> UUID:
    with connect() as conn:
        user = conn.execute(
            "SELECT id, password_hash FROM users WHERE email = %s", (email.lower(),)
        ).fetchone()
    try:
        _hasher.verify(user["password_hash"] if user else _NOBODY, password)
    except VerificationError:
        user = None
    if user is None:
        raise AccountError("The email or password is not correct.")
    return user["id"]


def start_session(user_id: UUID) -> str:
    token = secrets.token_urlsafe(32)
    with connect() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at <= now()")
        conn.execute(
            """INSERT INTO sessions (token_hash, user_id, expires_at)
               VALUES (%s, %s, now() + make_interval(days => %s))""",
            (hash_token(token), user_id, SESSION_DAYS),
        )
    return token


def end_session(token: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM sessions WHERE token_hash = %s", (hash_token(token),))


def user_of_session(token: str | None) -> dict | None:
    if not token:
        return None
    with connect() as conn:
        return conn.execute(
            """SELECT users.id, users.email, users.is_admin
               FROM sessions JOIN users ON users.id = sessions.user_id
               WHERE sessions.token_hash = %s AND sessions.expires_at > now()""",
            (hash_token(token),),
        ).fetchone()


def make_admin(email: str) -> bool:
    with connect() as conn:
        return conn.execute(
            "UPDATE users SET is_admin = true WHERE email = %s", (email.lower(),)
        ).rowcount > 0


def favourites(user_id: UUID) -> list[UUID]:
    with connect() as conn:
        rows = conn.execute("SELECT document_id FROM favourites WHERE user_id = %s", (user_id,))
        return [row["document_id"] for row in rows]


def set_favourite(user_id: UUID, document_id: UUID, on: bool) -> None:
    with connect() as conn:
        if on:
            # Only listed policies: a private upload cannot be saved by its id.
            conn.execute(
                """INSERT INTO favourites (user_id, document_id)
                   SELECT %s, id FROM documents WHERE id = %s AND token_hash IS NULL
                   ON CONFLICT DO NOTHING""",
                (user_id, document_id),
            )
        else:
            conn.execute(
                "DELETE FROM favourites WHERE user_id = %s AND document_id = %s", (user_id, document_id)
            )
