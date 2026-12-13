import pytest
from conf import parse_line
def test_simple():
    assert parse_line("a=1") == ("a", "1")
def test_strip():
    assert parse_line("  key  =  value  ") == ("key", "value")
def test_value_contains_equals():
    assert parse_line("url=http://x/?a=b") == ("url", "http://x/?a=b")
def test_comment():
    assert parse_line("# comment") is None
    assert parse_line("   ") is None
    assert parse_line("") is None
def test_quoted():
    assert parse_line('a="  spaced  "') == ("a", "  spaced  ")
    assert parse_line("a='x'") == ("a", "x")
def test_invalid():
    with pytest.raises(ValueError):
        parse_line("noequals")
