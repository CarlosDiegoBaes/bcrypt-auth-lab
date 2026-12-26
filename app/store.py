from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


class UserStore:
    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute(
                "CREATE TABLE IF NOT EXISTS users ("
                "username TEXT PRIMARY KEY, password_hash TEXT NOT NULL) WITHOUT ROWID"
            )

    def create(self, username: str, password_hash: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?) "
                "ON CONFLICT (username) DO NOTHING",
                (username, password_hash),
            )
            return cursor.rowcount == 1

    def password_hash(self, username: str) -> str | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT password_hash FROM users WHERE username = ?", (username,)
            ).fetchone()
        return None if row is None else str(row[0])

    def replace_hash(self, username: str, expected: str, replacement: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE users SET password_hash = ? WHERE username = ? AND password_hash = ?",
                (replacement, username, expected),
            )
            return cursor.rowcount == 1

    def highest_bcrypt_cost(self) -> int:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT MAX(CAST(substr(password_hash, 5, 2) AS INTEGER)) FROM users "
                "WHERE password_hash LIKE '$2%'"
            ).fetchone()
        return int(row[0] or 0)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self._path, timeout=5)
        try:
            with connection:
                yield connection
        finally:
            connection.close()
