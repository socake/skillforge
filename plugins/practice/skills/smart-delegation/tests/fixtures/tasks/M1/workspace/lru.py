class TTLCache:
    """LRU + TTL 缓存。时间由调用方传入，不用 time.time()。"""
    def __init__(self, capacity: int, ttl: float):
        raise NotImplementedError

    def get(self, key, now):
        raise NotImplementedError

    def put(self, key, value, now):
        raise NotImplementedError

    def __len__(self):
        raise NotImplementedError
