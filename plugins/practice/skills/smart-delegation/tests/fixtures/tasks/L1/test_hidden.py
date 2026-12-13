import pytest
from bus.core import EventBus
def test_subscribe_publish():
    got = []
    b = EventBus()
    b.subscribe("x", got.append)
    b.publish("x", 1)
    assert got == [1]
def test_multiple_handlers_in_order():
    got = []
    b = EventBus()
    b.subscribe("x", lambda p: got.append(("a", p)))
    b.subscribe("x", lambda p: got.append(("b", p)))
    b.publish("x", 1)
    assert got == [("a",1),("b",1)]
def test_wildcard():
    got = []
    b = EventBus()
    b.subscribe("user.*", got.append)
    b.publish("user.created", 1)
    b.publish("user.deleted", 2)
    b.publish("order.created", 3)
    assert got == [1, 2]
def test_unsubscribe():
    got = []
    b = EventBus()
    h = b.subscribe("x", got.append)
    b.publish("x", 1)
    b.unsubscribe(h)
    b.publish("x", 2)
    assert got == [1]
def test_handler_exception_isolated():
    got = []
    b = EventBus()
    b.subscribe("x", lambda p: (_ for _ in ()).throw(ValueError("boom")))
    b.subscribe("x", got.append)
    b.publish("x", 1)      # must not raise
    assert got == [1]
def test_errors_recorded():
    b = EventBus()
    b.subscribe("x", lambda p: (_ for _ in ()).throw(ValueError("boom")))
    b.publish("x", 1)
    assert len(b.errors) == 1
    assert isinstance(b.errors[0][1], ValueError)
def test_middleware_can_transform():
    got = []
    b = EventBus()
    b.use(lambda topic, payload: (topic, payload * 10))
    b.subscribe("x", got.append)
    b.publish("x", 2)
    assert got == [20]
def test_middleware_can_drop():
    got = []
    b = EventBus()
    b.use(lambda topic, payload: None)
    b.subscribe("x", got.append)
    b.publish("x", 2)
    assert got == []
def test_middleware_order():
    b = EventBus(); got = []
    b.use(lambda t, p: (t, p + 1))
    b.use(lambda t, p: (t, p * 2))
    b.subscribe("x", got.append)
    b.publish("x", 1)
    assert got == [4]
def test_replay():
    b = EventBus()
    b.publish("x", 1); b.publish("y", 2); b.publish("x", 3)
    got = []
    b.subscribe("x", got.append)
    b.replay("x")
    assert got == [1, 3]
def test_replay_uses_post_middleware_payload():
    b = EventBus()
    b.use(lambda t, p: (t, p * 10))
    b.publish("x", 1)
    got = []
    b.subscribe("x", got.append)
    b.replay("x")
    assert got == [10]
def test_replay_wildcard():
    b = EventBus()
    b.publish("user.a", 1); b.publish("order.a", 2)
    got = []
    b.subscribe("user.*", got.append)
    b.replay("user.*")
    assert got == [1]
