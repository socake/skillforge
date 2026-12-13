import functools
import time


def retry(times=3, backoff=None, on=(Exception,), sleeper=time.sleep):
    """返回一个装饰器。backoff(attempt) -> 睡眠秒数，通过 sleeper 注入。

    - 最多调用被装饰函数 times 次
    - 只有 on 里列出的异常类型才重试，其它立即抛出
    - 全部失败时抛出最后一次的异常
    - 每次失败后（最后一次除外）调用 sleeper(backoff(attempt))，attempt 从 1 开始
    - backoff 为 None 时不睡
    """
    if on is None:
        on = ()
    elif isinstance(on, type) and issubclass(on, BaseException):
        on = (on,)
    else:
        on = tuple(on)

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            attempt = 1
            while True:
                try:
                    return func(*args, **kwargs)
                except on:
                    # 已经是最后一次尝试 -> 抛出最后一次的异常
                    if attempt >= times:
                        raise
                    if backoff is not None:
                        sleeper(backoff(attempt))
                    attempt += 1

        return wrapper

    return decorator
