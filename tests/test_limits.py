from concurrent.futures import ThreadPoolExecutor

from app import limits
from app.limits import AttemptLimiter


class Clock:
    now = 100.0

    def __call__(self) -> float:
        return self.now


def test_attempts_recover_as_the_window_moves() -> None:
    clock = Clock()
    limiter = AttemptLimiter(2, 60, clock)
    assert limiter.reserve("diego") is None
    clock.now += 20
    assert limiter.reserve("diego") is None
    assert limiter.reserve("diego") == 40
    assert limiter.reserve("someone else") is None
    clock.now += 40
    assert limiter.reserve("diego") is None
    assert limiter.reserve("diego") == 20


def test_blocked_attempts_do_not_extend_the_wait() -> None:
    clock = Clock()
    limiter = AttemptLimiter(1, 60, clock)
    limiter.reserve("diego")
    for _ in range(10):
        clock.now += 5
        assert limiter.reserve("diego") is not None
    clock.now += 10
    assert limiter.reserve("diego") is None


def test_simultaneous_attempts_cannot_exceed_the_limit() -> None:
    limiter = AttemptLimiter(5, 60)
    with ThreadPoolExecutor(16) as pool:
        results = list(pool.map(lambda _: limiter.reserve("diego"), range(200)))
    assert results.count(None) == 5


def test_expired_keys_are_forgotten(monkeypatch) -> None:
    monkeypatch.setattr(limits, "PRUNE_ABOVE", 3)
    clock = Clock()
    limiter = AttemptLimiter(1, 60, clock)
    for name in "abcd":
        limiter.reserve(name)
    clock.now += 60
    limiter.reserve("e")
    assert set(limiter._attempts) == {"e"}
