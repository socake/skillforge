from globmatch import match
def test_literal():
    assert match("a/b.txt", "a/b.txt")
    assert not match("a/b.txt", "a/c.txt")
def test_star_single_segment():
    assert match("a/*.txt", "a/b.txt")
    assert not match("a/*.txt", "a/b/c.txt")
    assert match("*.py", "x.py")
    assert not match("*.py", "d/x.py")
def test_doublestar():
    assert match("a/**/c.txt", "a/c.txt")
    assert match("a/**/c.txt", "a/b/c.txt")
    assert match("a/**/c.txt", "a/b/c/d/c.txt")
    assert not match("a/**/c.txt", "x/b/c.txt")
def test_doublestar_tail():
    assert match("src/**", "src/a.py")
    assert match("src/**", "src/a/b/c.py")
    assert match("**", "anything/at/all")
def test_question():
    assert match("a?.py", "ab.py")
    assert not match("a?.py", "abc.py")
    assert not match("a?.py", "a/.py")
def test_star_not_cross_slash():
    assert not match("*", "a/b")
def test_regex_chars_literal():
    assert match("a.b", "a.b")
    assert not match("a.b", "axb")
    assert match("a+b", "a+b")
