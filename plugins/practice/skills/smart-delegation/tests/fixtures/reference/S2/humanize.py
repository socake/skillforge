_UNITS = ("B", "KiB", "MiB", "GiB", "TiB", "PiB")


def human_bytes(n: int) -> str:
    """字节数转 1024 进制可读字符串，形如 `1.5 KiB`。

    B 不带小数，其余单位保留 1 位小数。负数保留负号。
    """
    neg = n < 0
    value = abs(n)

    idx = 0
    while value >= 1024 and idx < len(_UNITS) - 1:
        value /= 1024.0
        idx += 1

    if idx == 0:
        text = "%d %s" % (value, _UNITS[idx])
    else:
        # 四舍五入后可能进位到 1024.0，需再退一档（除非已是最大单位）
        if round(value, 1) >= 1024.0 and idx < len(_UNITS) - 1:
            value /= 1024.0
            idx += 1
        text = "%.1f %s" % (value, _UNITS[idx])

    return "-" + text if neg else text
