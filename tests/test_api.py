from __future__ import annotations

import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.passwords import PasswordService
from app.store import UserStore
from tests.conftest import PASSWORD, MakeClient, count_bcrypt_rounds


def register(client: TestClient, username: str = "diego", password: str = PASSWORD):
    return client.post("/api/register", json={"username": username, "password": password})


def login(client: TestClient, username: str = "diego", password: str = PASSWORD):
    return client.post("/api/login", json={"username": username, "password": password})


def outdated(client: TestClient, record: str, username: str = "diego"):
    body = {"username": username, "password": PASSWORD, "record": record}
    return client.post("/api/lab/accounts", json=body)


def stored_hash(database: Path, username: str = "diego") -> str:
    with sqlite3.connect(database) as connection:
        query = "SELECT password_hash FROM users WHERE username = ?"
        return connection.execute(query, (username,)).fetchone()[0]


def test_register_then_login_survives_a_restart(make_client: MakeClient) -> None:
    assert register(make_client()).status_code == 201
    response = login(make_client(), " DIEGO ")
    assert response.status_code == 200
    current = {"scheme": "bcrypt", "cost": 6}
    assert response.json() == {
        "username": "diego",
        "before": current,
        "after": current,
        "upgraded": False,
    }


def test_duplicate_registration_keeps_the_first_password(client: TestClient) -> None:
    register(client)
    assert register(client, "Diego", "a different long password").status_code == 409
    assert login(client).status_code == 200


def test_unknown_user_and_wrong_password_look_the_same(client: TestClient) -> None:
    register(client)
    wrong, unknown = login(client, password="not the password"), login(client, "nobody")
    assert (wrong.status_code, wrong.json()) == (unknown.status_code, unknown.json())
    assert wrong.status_code == 401
    ignored = {"date"}
    assert {k: v for k, v in wrong.headers.items() if k not in ignored} == {
        k: v for k, v in unknown.headers.items() if k not in ignored
    }


@pytest.mark.parametrize("username", ["nobody", "legacy", "low-cost", "diego"])
def test_failed_logins_cost_the_same_whoever_is_asked_for(
    make_client: MakeClient, monkeypatch: pytest.MonkeyPatch, username: str
) -> None:
    client = make_client(bcrypt_cost=11)
    register(client)
    outdated(client, "sha256", "legacy")
    outdated(client, "bcrypt-10", "low-cost")
    rounds = count_bcrypt_rounds(monkeypatch)
    assert login(client, username, "not the password").status_code == 401
    assert sum(rounds) == 2**11


@pytest.mark.parametrize(
    ("record", "before"),
    [
        ("sha256", {"scheme": "sha256", "cost": None}),
        ("bcrypt-10", {"scheme": "bcrypt", "cost": 10}),
    ],
)
def test_outdated_records_upgrade_only_after_a_correct_login(
    make_client: MakeClient, database: Path, record: str, before: dict[str, object]
) -> None:
    client = make_client(bcrypt_cost=11)
    assert outdated(client, record).status_code == 201
    original = stored_hash(database)
    assert login(client, password="not the password").status_code == 401
    assert stored_hash(database) == original

    first = login(client).json()
    assert first["upgraded"] and first["before"] == before
    assert first["after"] == {"scheme": "bcrypt", "cost": 11}
    upgraded = stored_hash(database)
    assert upgraded.startswith("$2b$11$")

    assert login(client).json()["upgraded"] is False
    assert stored_hash(database) == upgraded


def test_simultaneous_logins_upgrade_once(make_client: MakeClient, database: Path) -> None:
    client = make_client(account_attempts=20)
    outdated(client, "sha256")
    with ThreadPoolExecutor(8) as pool:
        responses = list(pool.map(lambda _: login(client), range(8)))
    assert {response.status_code for response in responses} == {200}
    assert sum(response.json()["upgraded"] for response in responses) == 1
    assert login(client).status_code == 200


def test_a_password_changed_mid_login_is_not_overwritten(
    client: TestClient, database: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    outdated(client, "sha256")
    newer = PasswordService(6).hash("the newer long password")
    real_hash = PasswordService.hash

    def change_password_first(self: PasswordService, password: str) -> str:
        with sqlite3.connect(database) as connection:
            connection.execute("UPDATE users SET password_hash = ?", (newer,))
        return real_hash(self, password)

    monkeypatch.setattr(PasswordService, "hash", change_password_first)
    assert login(client).json()["upgraded"] is False
    assert stored_hash(database) == newer


def test_account_limit_stops_hashing_and_treats_unknown_names_the_same(
    make_client: MakeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = make_client(account_attempts=3)
    register(client)
    for username in ("diego", "nobody"):
        for _ in range(3):
            assert login(client, username, "not the password").status_code == 401

    def fail(*_: object) -> None:
        raise AssertionError("hashed while throttled")

    monkeypatch.setattr(PasswordService, "verify", fail)
    monkeypatch.setattr(PasswordService, "reject_unknown", fail)
    for username in ("diego", "nobody"):
        blocked = login(client, username)
        assert blocked.status_code == 429
        assert int(blocked.headers["retry-after"]) == blocked.json()["retry_after"] > 0


def test_client_limit_covers_many_accounts_and_registration(make_client: MakeClient) -> None:
    client = make_client(client_attempts=4)
    for number in range(4):
        assert login(client, f"user{number}").status_code == 401
    assert login(client, "user9").status_code == 429
    assert register(client).status_code == 429


def test_one_client_cannot_use_up_the_limit_of_another(make_client: MakeClient) -> None:
    app = make_client(client_attempts=1).app
    first, second = TestClient(app, client=("10.0.0.1", 1)), TestClient(app, client=("10.0.0.2", 1))
    assert login(first, "nobody").status_code == 401
    assert login(first, "nobody").status_code == 429
    assert login(second, "nobody").status_code == 401


def test_throttled_registration_does_not_hash(
    make_client: MakeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = make_client(client_attempts=1)
    login(client, "nobody")
    rounds = count_bcrypt_rounds(monkeypatch)
    assert register(client).status_code == 429
    assert outdated(client, "bcrypt-10").status_code == 429
    assert rounds == []


def test_a_locked_database_postpones_the_upgrade(
    client: TestClient, database: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    outdated(client, "sha256")
    original = stored_hash(database)

    def locked(*_: object) -> bool:
        raise sqlite3.OperationalError("database is locked")

    with monkeypatch.context() as patch:
        patch.setattr(UserStore, "replace_hash", locked)
        response = login(client)
    assert response.status_code == 200
    assert response.json()["upgraded"] is False
    assert stored_hash(database) == original
    assert login(client).json()["upgraded"] is True


def test_cost_cannot_drop_below_stored_records(make_client: MakeClient) -> None:
    register(make_client(bcrypt_cost=7))
    with pytest.raises(ValueError, match="BCRYPT_COST"):
        make_client(bcrypt_cost=6)


def test_the_page_is_served_with_security_headers(client: TestClient) -> None:
    response = client.get("/")
    assert "bcrypt auth lab" in response.text
    policy = response.headers["content-security-policy"]
    assert "default-src 'none'" in policy and "unsafe" not in policy
    assert login(client, "nobody").headers["cache-control"] == "no-store"


def test_a_correct_login_resets_the_account_count(make_client: MakeClient) -> None:
    client = make_client(account_attempts=3)
    register(client)
    for _ in range(3):
        login(client, password="not the password")
        login(client, password="not the password")
        assert login(client).status_code == 200


def test_password_boundaries(client: TestClient) -> None:
    assert register(client, "short", "a" * 14).status_code == 422
    assert register(client, "minimum", "a" * 15).status_code == 201
    assert register(client, "longest", "a" * 72).status_code == 201
    assert register(client, "toolong", "a" * 73).status_code == 422
    assert login(client, "longest", "a" * 73).status_code == 422
    assert login(client, "nobody", "a" * 73).status_code == 422


@pytest.mark.parametrize("username", ["", "ab", "a" * 33, "has space", "<script>", "ñandú"])
def test_bad_usernames_are_refused(client: TestClient, username: str) -> None:
    assert register(client, username).status_code == 422


@pytest.mark.parametrize(
    "body", [b"", b"not json", b"[]", b'{"username":"diego"}', b'{"username":1,"password":null}']
)
def test_malformed_requests_are_refused(client: TestClient, body: bytes) -> None:
    headers = {"content-type": "application/json"}
    assert client.post("/api/login", content=body, headers=headers).status_code == 422


def test_unpaired_surrogates_are_refused(client: TestClient) -> None:
    body = b'{"username":"diego","password":"\\ud800 a long enough password"}'
    headers = {"content-type": "application/json"}
    response = client.post("/api/register", content=body, headers=headers)
    assert response.status_code == 422
    assert "position" not in response.text


def test_passwords_stay_out_of_responses_logs_and_the_database(
    client: TestClient, database: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    too_long = PASSWORD * 5
    responses = [
        register(client),
        login(client),
        login(client, password=PASSWORD + "!"),
        register(client, "x", PASSWORD),
        register(client, "diego2", too_long),
        login(client, "diego", too_long),
        client.post("/api/login", json={"username": PASSWORD, "password": 5}),
    ]
    assert not any(PASSWORD in response.text for response in responses)
    assert PASSWORD not in caplog.text
    for file in database.parent.iterdir():
        assert PASSWORD.encode() not in file.read_bytes()


def test_lab_accounts_need_lab_mode(make_client: MakeClient) -> None:
    client = make_client(lab_mode=False)
    assert outdated(client, "sha256").status_code in {404, 405}
    assert login(client).status_code == 401
    assert client.get("/api/policy").json()["lab_mode"] is False
