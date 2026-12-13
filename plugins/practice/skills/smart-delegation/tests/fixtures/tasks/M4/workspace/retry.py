def retry(times=3, backoff=None, on=(Exception,)):
    """返回一个装饰器。backoff(attempt) -> 睡眠秒数，通过 sleeper 注入。"""
    raise NotImplementedError
