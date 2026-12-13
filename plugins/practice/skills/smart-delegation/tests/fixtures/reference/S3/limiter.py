class RateLimiter:
    """每 window_sec 秒最多允许 max_calls 次。allow(now) 返回 bool。"""
    def __init__(self, max_calls, window_sec):
        self.max_calls = max_calls
        self.window_sec = window_sec
        self.hits = []

    def allow(self, now):
        self.hits = [t for t in self.hits if t >= now - self.window_sec]
        if len(self.hits) >= self.max_calls:
            return False
        self.hits.append(now)
        return True
