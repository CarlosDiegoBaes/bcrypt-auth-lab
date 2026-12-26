import pytest

from app.passwords import PasswordService, fits_bcrypt, hash_bcrypt, hash_sha256, inspect_hash
from tests.conftest import PASSWORD, count_bcrypt_rounds

COST = 7


def test_same_password_gets_a_new_salt_each_time() -> None:
    service = PasswordService(COST)
    first, second = service.hash(PASSWORD), service.hash(PASSWORD)
    assert first != second
    assert first.startswith("$2b$07$")
    assert service.verify(PASSWORD, first) and service.verify(PASSWORD, second)
    assert not service.verify(PASSWORD + "!", first)


@pytest.mark.parametrize(
    ("stored", "outdated"),
    [
        (hash_sha256(PASSWORD), True),
        (hash_bcrypt(PASSWORD, COST - 1), True),
        (hash_bcrypt(PASSWORD, COST), False),
        (hash_bcrypt(PASSWORD, COST + 1), False),
    ],
)
def test_only_weaker_records_need_a_rehash(stored: str, outdated: bool) -> None:
    service = PasswordService(COST)
    assert service.needs_rehash(stored) is outdated
    assert service.verify(PASSWORD, stored)


@pytest.mark.parametrize("stored", ["", "plaintext", "sha256$abc", "$2b$12$short", "$1$x$y"])
def test_unknown_formats_are_refused(stored: str) -> None:
    with pytest.raises(ValueError, match="unrecognized"):
        inspect_hash(stored)


def test_the_limit_counts_bytes_not_characters() -> None:
    assert fits_bcrypt("a" * 72)
    assert not fits_bcrypt("a" * 73)
    assert fits_bcrypt("ñ" * 36)
    assert not fits_bcrypt("ñ" * 37)


@pytest.mark.parametrize(
    "stored",
    [
        None,
        hash_sha256(PASSWORD),
        hash_bcrypt(PASSWORD, 4),
        hash_bcrypt(PASSWORD, COST - 1),
        hash_bcrypt(PASSWORD, COST),
    ],
    ids=["unknown", "sha256", "cost-4", "one-below", "current"],
)
def test_every_failed_login_does_the_same_bcrypt_work(
    stored: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    rounds = count_bcrypt_rounds(monkeypatch)
    service = PasswordService(COST)
    if stored is None:
        service.reject_unknown("wrong password here")
    else:
        assert not service.verify("wrong password here", stored)
    assert sum(rounds) == 2**COST
