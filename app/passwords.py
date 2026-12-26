from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass

import bcrypt

MIN_LENGTH = 15
MAX_BYTES = 72
LOWEST_COST = 4

_BCRYPT = re.compile(r"\$2[aby]\$(\d\d)\$[./A-Za-z0-9]{53}")
_SHA256 = re.compile(r"sha256\$([0-9a-f]{64})")
_BURN_SALT = "abcdefghijklmnopqrstuu"


@dataclass(frozen=True)
class HashInfo:
    scheme: str
    cost: int | None


class PasswordService:
    def __init__(self, cost: int) -> None:
        self.cost = cost

    def hash(self, password: str) -> str:
        return hash_bcrypt(password, self.cost)

    def verify(self, password: str, stored: str) -> bool:
        secret = password.encode()
        info = inspect_hash(stored)
        if info.cost is None:
            matches = hmac.compare_digest(hash_sha256(password), stored)
            self._burn(secret, LOWEST_COST)
            self._top_up(secret, LOWEST_COST)
            return matches
        matches = bcrypt.checkpw(secret, stored.encode())
        self._top_up(secret, info.cost)
        return matches

    def reject_unknown(self, password: str) -> None:
        self._burn(password.encode(), self.cost)

    def needs_rehash(self, stored: str) -> bool:
        cost = inspect_hash(stored).cost
        return cost is None or cost < self.cost

    def _top_up(self, secret: bytes, spent_cost: int) -> None:
        for cost in range(spent_cost, self.cost):
            self._burn(secret, cost)

    @staticmethod
    def _burn(secret: bytes, cost: int) -> None:
        bcrypt.hashpw(secret, f"$2b${cost:02d}${_BURN_SALT}".encode())


def fits_bcrypt(password: str) -> bool:
    return len(password.encode()) <= MAX_BYTES


def hash_bcrypt(password: str, cost: int) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(cost)).decode()


def hash_sha256(password: str) -> str:
    return f"sha256${hashlib.sha256(password.encode()).hexdigest()}"


def inspect_hash(stored: str) -> HashInfo:
    if match := _BCRYPT.fullmatch(stored):
        return HashInfo("bcrypt", int(match[1]))
    if _SHA256.fullmatch(stored):
        return HashInfo("sha256", None)
    raise ValueError("unrecognized password hash format")
