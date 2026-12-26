import pytest

from app.config import Settings, load_settings


def test_defaults() -> None:
    assert load_settings({}) == Settings()


@pytest.mark.parametrize(
    "env",
    [
        {"BCRYPT_COST": "9"},
        {"BCRYPT_COST": "17"},
        {"BCRYPT_COST": "twelve"},
        {"BCRYPT_COST": ""},
        {"ACCOUNT_ATTEMPTS": "0"},
        {"CLIENT_ATTEMPTS": "-1"},
        {"ATTEMPT_WINDOW_SECONDS": "0"},
        {"LAB_MODE": "yes"},
        {"DATABASE_PATH": ":memory:"},
    ],
)
def test_unsafe_settings_are_refused(env: dict[str, str]) -> None:
    with pytest.raises(ValueError, match=next(iter(env))):
        load_settings(env)
