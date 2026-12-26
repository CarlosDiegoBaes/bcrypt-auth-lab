from pathlib import Path

from app.store import UserStore


def test_a_stale_upgrade_never_replaces_a_newer_hash(database: Path) -> None:
    store = UserStore(database)
    assert store.create("diego", "old")
    assert store.replace_hash("diego", "old", "changed password")
    assert not store.replace_hash("diego", "old", "late upgrade")
    assert store.password_hash("diego") == "changed password"


def test_a_username_can_only_be_created_once(database: Path) -> None:
    store = UserStore(database)
    assert store.create("diego", "first")
    assert not store.create("diego", "second")
    assert store.password_hash("diego") == "first"
    assert store.password_hash("nobody") is None
