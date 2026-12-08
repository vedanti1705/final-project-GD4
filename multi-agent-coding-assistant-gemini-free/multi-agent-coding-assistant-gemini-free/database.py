import hashlib
import json
import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any


DATABASE_PATH = os.path.join(os.path.dirname(__file__), "app.db")


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db() -> None:
    with _connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                prompt TEXT NOT NULL,
                files_json TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS sessions_user_id_idx ON sessions(user_id);
            """
        )


def _hash_password(password: str, salt: str | None = None) -> str:
    actual_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), actual_salt.encode("utf-8"), 120_000
    ).hex()
    return f"{actual_salt}${digest}"


def _verify_password(password: str, stored_hash: str) -> bool:
    salt, _, expected_digest = stored_hash.partition("$")
    return bool(expected_digest) and secrets.compare_digest(
        _hash_password(password, salt), stored_hash
    )


def _public_user(row: sqlite3.Row) -> dict[str, str]:
    return {"id": row["id"], "name": row["name"], "email": row["email"]}


def create_user(name: str, email: str, password: str) -> dict[str, str]:
    user_id = secrets.token_urlsafe(16)
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as connection:
        connection.execute(
            "INSERT INTO users (id, name, email, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, name.strip(), email.strip().lower(), _hash_password(password), created_at),
        )
        row = connection.execute(
            "SELECT id, name, email FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    return _public_user(row)


def authenticate_user(email: str, password: str) -> dict[str, str] | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT id, name, email, password_hash FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
    if row is None or not _verify_password(password, row["password_hash"]):
        return None
    return _public_user(row)


def create_session(user_id: str) -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)
    created_at = now.isoformat()
    expires_at = (now + timedelta(days=30)).isoformat()
    with _connect() as connection:
        connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (created_at,))
        connection.execute(
            "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token_hash, user_id, created_at, expires_at),
        )
    return token, expires_at


def get_session_user(token: str) -> dict[str, str] | None:
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as connection:
        row = connection.execute(
            "SELECT users.id, users.name, users.email FROM sessions "
            "JOIN users ON users.id = sessions.user_id "
            "WHERE sessions.token_hash = ? AND sessions.expires_at > ?",
            (token_hash, now),
        ).fetchone()
    return _public_user(row) if row else None


def revoke_session(token: str) -> None:
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect() as connection:
        connection.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


def save_project(
    prompt: str,
    files: dict[str, str],
    metrics: dict[str, Any],
    user_id: str | None = None,
) -> str:
    project_id = secrets.token_urlsafe(16)
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as connection:
        connection.execute(
            "INSERT INTO projects (id, user_id, prompt, files_json, metrics_json, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                project_id,
                user_id,
                prompt,
                json.dumps(files),
                json.dumps(metrics),
                created_at,
            ),
        )
    return project_id


def list_projects(user_id: str | None = None) -> list[dict[str, Any]]:
    query = "SELECT id, user_id, prompt, files_json, metrics_json, created_at FROM projects"
    params: tuple[str, ...] = ()
    if user_id:
        query += " WHERE user_id = ?"
        params = (user_id,)
    query += " ORDER BY created_at DESC"

    with _connect() as connection:
        rows = connection.execute(query, params).fetchall()
    return [
        {
            "id": row["id"],
            "user_id": row["user_id"],
            "prompt": row["prompt"],
            "files": json.loads(row["files_json"]),
            "metrics": json.loads(row["metrics_json"]),
            "created_at": row["created_at"],
        }
        for row in rows
    ]


init_db()