def compare(a: str, b: str) -> int:
    """比较点分版本号。a<b 返回 -1，a>b 返回 1，相等返回 0。

    段数可以不同，缺失段视为 0。每段按数值比较，而非字符串比较。
    """
    pa = _parse(a)
    pb = _parse(b)
    n = max(len(pa), len(pb))
    for i in range(n):
        x = pa[i] if i < len(pa) else 0
        y = pb[i] if i < len(pb) else 0
        if x < y:
            return -1
        if x > y:
            return 1
    return 0


def _parse(v: str):
    if v is None:
        return []
    v = v.strip()
    if v == "":
        return []
    out = []
    for part in v.split("."):
        part = part.strip()
        if part == "":
            out.append(0)
            continue
        try:
            out.append(int(part))
        except ValueError:
            # 取前导数字部分，没有则视为 0
            digits = ""
            for ch in part:
                if ch.isdigit():
                    digits += ch
                else:
                    break
            out.append(int(digits) if digits else 0)
    return out
