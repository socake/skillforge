from mycsv import parse_csv
def test_plain():
    assert parse_csv("a,b\nc,d") == [["a","b"],["c","d"]]
def test_quoted_comma():
    assert parse_csv('a,"b,c",d') == [["a","b,c","d"]]
def test_escaped_quote():
    assert parse_csv('a,"he said ""hi""",b') == [["a",'he said "hi"',"b"]]
def test_newline_in_quotes():
    assert parse_csv('a,"line1\nline2",b') == [["a","line1\nline2","b"]]
def test_empty_fields():
    assert parse_csv("a,,b") == [["a","","b"]]
    assert parse_csv('a,"",b') == [["a","","b"]]
def test_trailing_newline():
    assert parse_csv("a,b\n") == [["a","b"]]
def test_crlf():
    assert parse_csv("a,b\r\nc,d") == [["a","b"],["c","d"]]
