import hashlib
import hmac
import secrets
import sqlite3
import time

from pydantic import BaseModel, Field, field_validator

from .storage import Storage

COOKIE_NAME = "crisischeck_session"
SESSION_SECONDS = 7 * 24 * 60 * 60


class Registration(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)
    email: str | None = Field(default=None, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower() or None
        return value


class Login(BaseModel):
    username: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


def password_hash(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)


def register(storage: Storage, credentials: Registration) -> int:
    salt = secrets.token_bytes(16)
    digest = password_hash(credentials.password, salt)
    try:
        with storage.conn:
            cursor = storage.conn.execute(
                "INSERT INTO users (username, email, salt, password_hash) VALUES (?, ?, ?, ?)",
                (credentials.username.lower(), credentials.email, salt, digest),
            )
            return cursor.lastrowid
    except sqlite3.IntegrityError as exc:
        if "users.email" in str(exc):
            raise ValueError("Tento e-mail už existuje.") from exc
        if "users.username" in str(exc):
            raise ValueError("Toto používateľské meno už existuje.") from exc
        raise


def authenticate(storage: Storage, credentials: Login) -> sqlite3.Row | None:
    identifier = credentials.username.strip().lower()
    user = storage.conn.execute(
        "SELECT id, username, salt, password_hash FROM users WHERE username = ? OR email = ?",
        (identifier, identifier),
    ).fetchone()
    salt = user["salt"] if user else bytes(16)
    digest = password_hash(credentials.password, salt)
    if user and hmac.compare_digest(digest, user["password_hash"]):
        return user
    return None


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def delete_session(storage: Storage, token: str | None) -> None:
    if token:
        with storage.conn:
            storage.conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(token),))


def create_session(storage: Storage, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    with storage.conn:
        storage.conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
        storage.conn.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
            (token_hash(token), user_id, now + SESSION_SECONDS),
        )
    return token


def session_user(storage: Storage, token: str | None) -> sqlite3.Row | None:
    if not token:
        return None
    return storage.conn.execute(
        """
        SELECT users.id, users.username
        FROM sessions JOIN users ON users.id = sessions.user_id
        WHERE sessions.token_hash = ? AND sessions.expires_at > ?
        """,
        (token_hash(token), int(time.time())),
    ).fetchone()
