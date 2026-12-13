# 实现重试装饰器

实现 `retry` 装饰器工厂。签名：`retry(times=3, backoff=None, on=(Exception,), sleeper=time.sleep)`
- 最多调用被装饰函数 `times` 次
- 只有 `on` 里列出的异常类型才重试，其它立即抛出
- 全部失败时抛出**最后一次**的异常
- 每次失败后（最后一次除外）调用 `sleeper(backoff(attempt))`，`attempt` 从 1 开始计数
- `backoff` 为 None 时不睡
- 保留原函数的 `__name__` / `__doc__`（用 functools.wraps）
