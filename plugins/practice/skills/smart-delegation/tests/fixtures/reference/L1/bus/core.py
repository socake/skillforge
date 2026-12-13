"""EventBus：订阅 / 发布 / 通配 topic / 中间件 / 重放。"""

from .middleware import DROP, MiddlewareChain, topic_matches


class Subscription:
    """subscribe 返回的订阅句柄。"""

    __slots__ = ("topic", "handler", "bus", "active")

    def __init__(self, topic, handler, bus=None):
        self.topic = topic
        self.handler = handler
        self.bus = bus
        self.active = True

    def unsubscribe(self):
        if self.bus is None:
            return False
        return self.bus.unsubscribe(self)

    def __repr__(self):
        return "<Subscription topic=%r handler=%r active=%r>" % (
            self.topic,
            getattr(self.handler, "__name__", self.handler),
            self.active,
        )


class EventBus:
    """subscribe/publish 事件总线。见 README。"""

    def __init__(self):
        # 按订阅顺序保存，保证 publish 时的调用顺序
        self._subs = []
        self._middleware = MiddlewareChain()
        # 中间件处理后的事件历史：[(topic, payload), ...]
        self.history = []
        # handler 抛出的异常：[(handler, exception), ...]
        self.errors = []

    # ---------- 订阅 ----------

    def subscribe(self, topic, handler):
        """订阅 topic（支持 `user.*` 通配），返回订阅句柄。"""
        if not callable(handler):
            raise TypeError("handler must be callable")
        sub = Subscription(topic, handler, self)
        self._subs.append(sub)
        return sub

    def unsubscribe(self, handle):
        """取消订阅。成功返回 True，句柄无效/已取消返回 False。"""
        if isinstance(handle, Subscription):
            if handle in self._subs:
                self._subs.remove(handle)
                handle.active = False
                return True
            return False
        # 容错：允许直接传 handler
        removed = False
        for sub in list(self._subs):
            if sub.handler is handle:
                self._subs.remove(sub)
                sub.active = False
                removed = True
        return removed

    # ---------- 中间件 ----------

    def use(self, fn):
        """注册中间件。fn(topic, payload) -> (topic, payload) 或 None（丢弃）。"""
        return self._middleware.add(fn)

    # ---------- 发布 ----------

    def publish(self, topic, payload=None):
        """按订阅顺序同步调用所有匹配 handler。

        - 先按注册顺序跑中间件链；任一中间件返回 None 则事件被丢弃
          （不入历史、不投递）
        - 单个 handler 抛异常不影响其它 handler，也不会让 publish 抛出，
          异常记入 self.errors
        返回实际调用的 handler 数量。
        """
        processed = self._middleware.process(topic, payload)
        if processed is DROP:
            return 0
        topic, payload = processed

        # 历史记录用的是中间件处理后的结果
        self.history.append((topic, payload))
        return self._dispatch(topic, payload)

    def _dispatch(self, topic, payload):
        count = 0
        # 快照一份，避免 handler 里增删订阅影响本次遍历
        for sub in list(self._subs):
            if not sub.active:
                continue
            if not topic_matches(sub.topic, topic):
                continue
            count += 1
            try:
                sub.handler(payload)
            except Exception as exc:  # noqa: BLE001 - 隔离 handler 异常
                self.errors.append((sub.handler, exc))
        return count

    # ---------- 重放 ----------

    def replay(self, topic=None):
        """把匹配的历史事件重新投给当前订阅者。

        用的是中间件处理后的 payload，重放时不再跑一遍中间件，
        也不会把重放的事件再次写进历史。
        返回本次重放触发的 handler 调用次数。
        """
        count = 0
        for hist_topic, payload in list(self.history):
            if topic is not None and not topic_matches(topic, hist_topic):
                continue
            count += self._dispatch(hist_topic, payload)
        return count
