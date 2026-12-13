def parse_line(line: str):
    """解析一行 `key=value` 配置。

    - 返回 (key, value) 元组
    - key / value 两侧空白 strip
    - 只按第一个 '=' 切分，value 里可以有 '='
    - 注释行（'#' 开头）、空行、纯空白行 -> None
    - value 被成对单/双引号包裹时去掉引号，内部空白保留
    - 没有 '=' 且不是注释/空行 -> ValueError
    """
    if line is None:
        raise ValueError("line must not be None")

    stripped = line.strip()

    if not stripped:
        return None
    if stripped.startswith("#"):
        return None

    if "=" not in stripped:
        raise ValueError("invalid config line (no '='): %r" % (line,))

    key, _, value = stripped.partition("=")
    key = key.strip()
    value = value.strip()

    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1]

    return (key, value)
