from limiter import RateLimiter
def test_under_limit():
    r = RateLimiter(3, 10)
    assert [r.allow(t) for t in (0, 1, 2)] == [True, True, True]
def test_at_limit_blocks():
    r = RateLimiter(3, 10)
    for t in (0, 1, 2):
        r.allow(t)
    assert r.allow(3) is False
def test_window_slides():
    r = RateLimiter(2, 10)
    r.allow(0); r.allow(1)
    assert r.allow(2) is False
    assert r.allow(11) is True
def test_blocked_call_not_recorded():
    r = RateLimiter(1, 10)
    assert r.allow(0) is True
    assert r.allow(1) is False
    assert r.allow(2) is False
    assert r.allow(10) is False
    assert r.allow(11) is True
