import pytest
from difflib2.diff import make_diff
from difflib2.patch import apply_diff, PatchError
def rt(a, b):
    """round-trip: applying the diff must reproduce b exactly"""
    ops = make_diff(a, b)
    assert apply_diff(a, ops) == b
    return ops
def test_identical():
    assert rt(["a","b"], ["a","b"]) == []
def test_pure_insert():
    rt([], ["a","b"])
    rt(["a"], ["a","b"])
    rt(["b"], ["a","b"])
def test_pure_delete():
    rt(["a","b"], [])
    rt(["a","b"], ["a"])
    rt(["a","b"], ["b"])
def test_replace_middle():
    rt(["a","X","c"], ["a","Y","c"])
def test_reorder():
    rt(["a","b","c"], ["c","b","a"])
def test_duplicates():
    rt(["a","a","a"], ["a","a"])
    rt(["a","b","a","b"], ["b","a","b","a"])
def test_long():
    a = [str(i) for i in range(40)]
    b = [str(i) for i in range(0, 40, 2)] + ["new"]
    rt(a, b)
def test_op_shape():
    ops = make_diff(["a"], ["b"])
    for o in ops:
        assert o[0] in ("insert", "delete")
        assert isinstance(o[1], int)
def test_minimal_for_append():
    """appending one line must not rewrite the whole file"""
    a = [str(i) for i in range(20)]
    ops = make_diff(a, a + ["new"])
    assert len(ops) == 1
def test_minimal_for_single_change():
    a = [str(i) for i in range(20)]
    b = list(a); b[10] = "changed"
    ops = make_diff(a, b)
    assert len(ops) == 2
def test_apply_rejects_bad_index():
    with pytest.raises(PatchError):
        apply_diff(["a"], [("delete", 99, "a")])
def test_apply_rejects_content_mismatch():
    with pytest.raises(PatchError):
        apply_diff(["a"], [("delete", 0, "WRONG")])
def test_apply_does_not_mutate_input():
    a = ["a","b"]
    apply_diff(a, make_diff(a, ["a"]))
    assert a == ["a","b"]
