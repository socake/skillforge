"""中间件相关实现：topic 通配匹配 + 中间件链。

core.py 从这里引用 `MiddlewareChain` 和 `topic_matches`。
"""

import fnmatch

# 丢弃标记：中间件返回 None 时用它表示"该事件被丢弃"
DROP = object()


def topic_matches(pattern, topic):
    """topic 通配匹配。

    `user.*` 匹配 `user.created`，不匹配 `order.created`。
    不含通配符时为精确匹配。
    """
    if pattern == topic:
        return True
    if not isinstance(pattern, str) or not isinstance(topic, str):
        return False
    if "*" not in pattern and "?" not in pattern and "[" not in pattern:
        return False
    return fnmatch.fnmatchcase(topic, pattern)


class MiddlewareChain:
    """按注册顺序链式执行的中间件集合。

    每个中间件 `fn(topic, payload)` 返回新的 `(topic, payload)`；
    返回 None 表示丢弃该事件（链条立即中断）。
    """

    def __init__(self):
        self._mws = []

    def __len__(self):
        return len(self._mws)

    def __iter__(self):
        return iter(self._mws)

    def add(self, fn):
        """注册一个中间件，返回它本身（方便当装饰器用）。"""
        if not callable(fn):
            raise TypeError("middleware must be callable")
        self._mws.append(fn)
        return fn

    def remove(self, fn):
        try:
            self._mws.remove(fn)
            return True
        except ValueError:
            return False

    def clear(self):
        self._mws.clear()

    def process(self, topic, payload):
        """跑完整条链。返回 `(topic, payload)`，被丢弃时返回 DROP。"""
        for fn in list(self._mws):
            result = fn(topic, payload)
            if result is None:
                return DROP
            if isinstance(result, tuple) and len(result) == 2:
                topic, payload = result
            elif isinstance(result, list) and len(result) == 2:
                topic, payload = result[0], result[1]
            else:
                # 容错：中间件只返回了新 payload
                payload = result
        return (topic, payload)
