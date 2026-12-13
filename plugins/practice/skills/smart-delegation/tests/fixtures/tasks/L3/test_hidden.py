import pytest
from logq.query import query
from logq.parser import parse

LINES = [
    'ts=2026-01-01T00:00:00Z level=info  msg="started up" svc=api latency=12',
    'ts=2026-01-01T00:00:01Z level=error msg="db timeout" svc=api latency=3021',
    'ts=2026-01-01T00:00:02Z level=warn  msg="slow query" svc=worker latency=850',
    'ts=2026-01-01T00:00:03Z level=error msg="db timeout" svc=worker latency=4000',
    'ts=2026-01-01T00:00:04Z level=info  msg="ok" svc=api',
]
def test_parse_basic():
    d = parse('a=1 b="x y" c=')
    assert d == {"a": "1", "b": "x y", "c": ""}
def test_parse_ignores_bad():
    assert parse("") == {}
def test_eq():
    r = query(LINES, 'level=error')
    assert len(r) == 2
def test_and():
    r = query(LINES, 'level=error AND svc=api')
    assert len(r) == 1 and r[0]["latency"] == "3021"
def test_or():
    r = query(LINES, 'level=warn OR level=error')
    assert len(r) == 3
def test_not():
    r = query(LINES, 'NOT level=info')
    assert len(r) == 3
def test_numeric_gt():
    r = query(LINES, 'latency>1000')
    assert len(r) == 2
def test_numeric_compares_as_number():
    r = query(LINES, 'latency>900')
    assert len(r) == 2      # 3021, 4000 -- not "850" lexically > "900"
def test_missing_field_never_matches():
    r = query(LINES, 'latency>0')
    assert len(r) == 4      # last line has no latency
    r2 = query(LINES, 'NOT latency>0')
    assert len(r2) == 1     # missing field -> predicate false -> NOT true
def test_quoted_value_with_space():
    r = query(LINES, 'msg="db timeout"')
    assert len(r) == 2
def test_precedence_not_over_and():
    r = query(LINES, 'NOT level=info AND svc=api')
    assert len(r) == 1
def test_precedence_and_over_or():
    r = query(LINES, 'svc=api AND level=error OR svc=worker AND level=warn')
    assert len(r) == 2
def test_parens():
    r = query(LINES, '(level=error OR level=warn) AND svc=worker')
    assert len(r) == 2
def test_contains():
    r = query(LINES, 'msg~timeout')
    assert len(r) == 2
def test_empty_result():
    assert query(LINES, 'svc=ghost') == []
