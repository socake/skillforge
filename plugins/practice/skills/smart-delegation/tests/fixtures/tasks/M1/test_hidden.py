from lru import TTLCache
SENT = object()
def test_basic():
    c = TTLCache(2, 10)
    c.put("a", 1, 0)
    assert c.get("a", 1) == 1
def test_miss_returns_none():
    c = TTLCache(2, 10)
    assert c.get("nope", 0) is None
def test_capacity_evicts_lru():
    c = TTLCache(2, 100)
    c.put("a", 1, 0); c.put("b", 2, 1)
    c.get("a", 2)             # a becomes most-recent
    c.put("c", 3, 3)          # evicts b
    assert c.get("b", 4) is None
    assert c.get("a", 4) == 1
    assert c.get("c", 4) == 3
def test_ttl_expiry():
    c = TTLCache(2, 10)
    c.put("a", 1, 0)
    assert c.get("a", 9) == 1
    assert c.get("a", 11) is None
def test_expired_entry_freed():
    c = TTLCache(1, 10)
    c.put("a", 1, 0)
    c.get("a", 20)
    assert len(c) == 0
def test_put_existing_refreshes():
    c = TTLCache(2, 10)
    c.put("a", 1, 0)
    c.put("a", 2, 5)
    assert c.get("a", 14) == 2
def test_len_excludes_expired():
    c = TTLCache(5, 10)
    c.put("a", 1, 0); c.put("b", 2, 0)
    c.put("c", 3, 20)
    assert len(c) == 1
def test_get_does_not_resurrect_ttl():
    c = TTLCache(5, 10)
    c.put("a", 1, 0)
    c.get("a", 5)
    assert c.get("a", 11) is None
