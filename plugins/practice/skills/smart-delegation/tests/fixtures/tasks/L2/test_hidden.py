import pytest
from sched.runner import Scheduler, CycleError
def test_linear_order():
    s = Scheduler(); log = []
    s.add("a", lambda: log.append("a"))
    s.add("b", lambda: log.append("b"), deps=["a"])
    s.run()
    assert log == ["a", "b"]
def test_diamond():
    s = Scheduler(); log = []
    for n, d in [("a", []), ("b", ["a"]), ("c", ["a"]), ("d", ["b","c"])]:
        s.add(n, (lambda n=n: log.append(n)), deps=d)
    s.run()
    assert log[0] == "a" and log[-1] == "d"
    assert set(log) == {"a","b","c","d"}
def test_cycle_detected():
    s = Scheduler()
    s.add("a", lambda: None, deps=["b"])
    s.add("b", lambda: None, deps=["a"])
    with pytest.raises(CycleError):
        s.run()
def test_self_cycle():
    s = Scheduler()
    s.add("a", lambda: None, deps=["a"])
    with pytest.raises(CycleError):
        s.run()
def test_missing_dep():
    s = Scheduler()
    s.add("a", lambda: None, deps=["ghost"])
    with pytest.raises(KeyError):
        s.run()
def test_failure_skips_dependents():
    s = Scheduler(); log = []
    s.add("a", lambda: (_ for _ in ()).throw(ValueError("boom")))
    s.add("b", lambda: log.append("b"), deps=["a"])
    s.add("c", lambda: log.append("c"))
    r = s.run()
    assert log == ["c"]
    assert r["a"] == "failed"
    assert r["b"] == "skipped"
    assert r["c"] == "ok"
def test_transitive_skip():
    s = Scheduler()
    s.add("a", lambda: (_ for _ in ()).throw(ValueError()))
    s.add("b", lambda: None, deps=["a"])
    s.add("c", lambda: None, deps=["b"])
    r = s.run()
    assert r["c"] == "skipped"
def test_results_captured():
    s = Scheduler()
    s.add("a", lambda: 42)
    r = s.run()
    assert r["a"] == "ok"
    assert s.results["a"] == 42
def test_errors_captured():
    s = Scheduler()
    err = ValueError("boom")
    s.add("a", lambda: (_ for _ in ()).throw(err))
    s.run()
    assert isinstance(s.errors["a"], ValueError)
def test_deterministic_order():
    """相同依赖的任务按 add 顺序执行"""
    s = Scheduler(); log = []
    s.add("root", lambda: log.append("root"))
    for n in ["z", "y", "x"]:
        s.add(n, (lambda n=n: log.append(n)), deps=["root"])
    s.run()
    assert log == ["root", "z", "y", "x"]
def test_rerun_is_clean():
    s = Scheduler(); log = []
    s.add("a", lambda: log.append("a"))
    s.run(); s.run()
    assert log == ["a", "a"]
def test_duplicate_add_raises():
    s = Scheduler()
    s.add("a", lambda: None)
    with pytest.raises(ValueError):
        s.add("a", lambda: None)
