from collections import OrderedDict


class TTLCache:
    """LRU + TTL 缓存。时间由调用方传入，不用 time.time()。"""

    def __init__(self, capacity: int, ttl: float):
        self.capacity = capacity
        self.ttl = ttl
        # key -> (value, 写入时间)；OrderedDict 尾部 = 最近使用
        self._data = OrderedDict()
        # 最近一次已知的时间，供 __len__ 判断过期使用
        self._now = 0

    # ---- internal helpers -------------------------------------------------

    def _expired(self, ts, now):
        return (now - ts) >= self.ttl

    def _purge(self, now):
        """清掉所有已过期条目（过期条目不占容量）。"""
        dead = [k for k, (_v, ts) in self._data.items() if self._expired(ts, now)]
        for k in dead:
            del self._data[k]

    def _touch_now(self, now):
        self._now = now

    # ---- public API -------------------------------------------------------

    def get(self, key, now):
        self._touch_now(now)
        self._purge(now)
        if key not in self._data:
            return None
        value, ts = self._data[key]
        # 命中不重置 TTL，只更新 LRU 顺序
        self._data.move_to_end(key)
        return value

    def put(self, key, value, now):
        self._touch_now(now)
        self._purge(now)
        # 已存在则更新值并重置 TTL
        self._data[key] = (value, now)
        self._data.move_to_end(key)
        while len(self._data) > self.capacity:
            self._data.popitem(last=False)
        return None

    def __len__(self):
        now = self._now
        return sum(1 for _v, ts in self._data.values() if not self._expired(ts, now))

    def __contains__(self, key):
        now = self._now
        if key not in self._data:
            return False
        return not self._expired(self._data[key][1], now)
