import pytest
from retry import retry
def test_success_first_try():
    calls = []
    @retry(times=3)
    def f():
        calls.append(1); return "ok"
    assert f() == "ok"
    assert len(calls) == 1
def test_retries_then_succeeds():
    calls = []
    @retry(times=3)
    def f():
        calls.append(1)
        if len(calls) < 3: raise ValueError("x")
        return "ok"
    assert f() == "ok"
    assert len(calls) == 3
def test_exhausts_and_reraises_last():
    calls = []
    @retry(times=2)
    def f():
        calls.append(1); raise ValueError("boom%d" % len(calls))
    with pytest.raises(ValueError) as e:
        f()
    assert "boom2" in str(e.value)
    assert len(calls) == 2
def test_only_retries_listed_exceptions():
    calls = []
    @retry(times=3, on=(KeyError,))
    def f():
        calls.append(1); raise ValueError("nope")
    with pytest.raises(ValueError):
        f()
    assert len(calls) == 1
def test_backoff_called_with_attempt():
    slept = []
    @retry(times=3, backoff=lambda a: a * 2, sleeper=slept.append)
    def f():
        raise ValueError()
    with pytest.raises(ValueError):
        f()
    assert slept == [2, 4]
def test_preserves_metadata():
    @retry(times=2)
    def myfunc(a, b=1):
        """docstring here"""
        return a + b
    assert myfunc.__name__ == "myfunc"
    assert myfunc.__doc__ == "docstring here"
    assert myfunc(1, b=2) == 3
