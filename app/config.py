from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

MIN_COST = 10
MAX_COST = 16


@dataclass(frozen=True)
class Settings:
    bcrypt_cost: int = 12
    database_path: Path = Path("data/auth.db")
    account_attempts: int = 5
    client_attempts: int = 30
    attempt_window_seconds: int = 300
    lab_mode: bool = False


def load_settings(env: Mapping[str, str] = os.environ) -> Settings:
    cost = _integer(env, "BCRYPT_COST", 12, MIN_COST, MAX_COST)
    lab_mode = env.get("LAB_MODE", "0")
    if lab_mode not in {"0", "1"}:
        raise ValueError("LAB_MODE must be 0 or 1")
    database_path = env.get("DATABASE_PATH") or "data/auth.db"
    if database_path == ":memory:":
        raise ValueError("DATABASE_PATH must be a file")
    return Settings(
        bcrypt_cost=cost,
        database_path=Path(database_path),
        account_attempts=_integer(env, "ACCOUNT_ATTEMPTS", 5, 1, 100),
        client_attempts=_integer(env, "CLIENT_ATTEMPTS", 30, 1, 10_000),
        attempt_window_seconds=_integer(env, "ATTEMPT_WINDOW_SECONDS", 300, 1, 86_400),
        lab_mode=lab_mode == "1",
    )


def _integer(env: Mapping[str, str], name: str, default: int, low: int, high: int) -> int:
    raw = env.get(name, str(default))
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{name} must be a whole number") from None
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return value
