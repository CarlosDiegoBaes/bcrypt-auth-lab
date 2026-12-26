from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import bcrypt
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.config import Settings

PASSWORD = "orbit velvet mug trail"
MakeClient = Callable[..., TestClient]


@pytest.fixture
def database(tmp_path: Path) -> Path:
    return tmp_path / "auth.db"


@pytest.fixture
def make_client(database: Path) -> MakeClient:
    def make(**overrides: object) -> TestClient:
        values = {"bcrypt_cost": 6, "database_path": database, "lab_mode": True} | overrides
        return TestClient(create_app(Settings(**values)))

    return make


@pytest.fixture
def client(make_client: MakeClient) -> TestClient:
    return make_client()


def count_bcrypt_rounds(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    rounds: list[int] = []
    real_hash, real_check = bcrypt.hashpw, bcrypt.checkpw

    def counted_hash(secret: bytes, salt: bytes) -> bytes:
        rounds.append(2 ** int(salt[4:6]))
        return real_hash(secret, salt)

    def counted_check(secret: bytes, hashed: bytes) -> bool:
        rounds.append(2 ** int(hashed[4:6]))
        return real_check(secret, hashed)

    monkeypatch.setattr(bcrypt, "hashpw", counted_hash)
    monkeypatch.setattr(bcrypt, "checkpw", counted_check)
    return rounds
