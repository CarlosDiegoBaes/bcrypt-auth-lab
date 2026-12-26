from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass

from app.config import MIN_COST
from app.limits import AttemptLimiter
from app.passwords import (
    HashInfo,
    PasswordService,
    hash_bcrypt,
    hash_sha256,
    inspect_hash,
)
from app.store import UserStore

logger = logging.getLogger("bcrypt_auth_lab")


class InvalidCredentials(Exception):
    pass


class UsernameTaken(Exception):
    pass


class TooManyAttempts(Exception):
    def __init__(self, retry_after: int) -> None:
        super().__init__("too many attempts")
        self.retry_after = retry_after


@dataclass(frozen=True)
class LoginResult:
    username: str
    before: HashInfo
    after: HashInfo
    upgraded: bool


class AuthService:
    def __init__(
        self,
        store: UserStore,
        passwords: PasswordService,
        accounts: AttemptLimiter,
        clients: AttemptLimiter,
    ) -> None:
        self._store = store
        self._passwords = passwords
        self._accounts = accounts
        self._clients = clients

    def register(self, username: str, password: str, client: str) -> None:
        self._reserve(self._clients, client)
        self._create(username, self._passwords.hash(password))
        logger.info("registration succeeded")

    def create_outdated(self, username: str, password: str, record: str, client: str) -> None:
        self._reserve(self._clients, client)
        outdated = hash_sha256(password) if record == "sha256" else hash_bcrypt(password, MIN_COST)
        self._create(username, outdated)
        logger.info("outdated lab account created")

    def login(self, username: str, password: str, client: str) -> LoginResult:
        self._reserve(self._clients, client)
        self._reserve(self._accounts, username)
        stored = self._store.password_hash(username)
        if stored is None:
            self._passwords.reject_unknown(password)
            raise self._failure()
        if not self._passwords.verify(password, stored):
            raise self._failure()
        self._accounts.clear(username)
        upgraded = self._upgrade(username, password, stored)
        logger.info("login succeeded upgraded=%s", upgraded)
        before = inspect_hash(stored)
        after = inspect_hash(self._store.password_hash(username) or stored)
        return LoginResult(username, before, after, upgraded)

    def _upgrade(self, username: str, password: str, stored: str) -> bool:
        if not self._passwords.needs_rehash(stored):
            return False
        replacement = self._passwords.hash(password)
        try:
            return self._store.replace_hash(username, stored, replacement)
        except sqlite3.OperationalError:
            logger.exception("upgrade postponed")
            return False

    def _create(self, username: str, password_hash: str) -> None:
        if not self._store.create(username, password_hash):
            raise UsernameTaken

    @staticmethod
    def _failure() -> InvalidCredentials:
        logger.info("login failed")
        return InvalidCredentials()

    @staticmethod
    def _reserve(limiter: AttemptLimiter, key: str) -> None:
        retry_after = limiter.reserve(key)
        if retry_after is not None:
            logger.warning("attempt throttled")
            raise TooManyAttempts(retry_after)
