import pytest
from verlib import compare
def test_basic():
    assert compare("1.0.0", "1.0.1") == -1
    assert compare("1.2.0", "1.1.9") == 1
    assert compare("2.0", "2.0.0") == 0
def test_unequal_length():
    assert compare("1.0", "1.0.0.0") == 0
    assert compare("1.0.1", "1.0") == 1
def test_numeric_not_lexical():
    assert compare("1.10.0", "1.9.0") == 1
    assert compare("0.0.100", "0.0.99") == 1
def test_leading_zeros():
    assert compare("1.01", "1.1") == 0
