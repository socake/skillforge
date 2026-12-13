import re

_cache = {}


def _translate(pattern: str) -> str:
    out = []
    i = 0
    n = len(pattern)
    while i < n:
        c = pattern[i]

        if c == "/":
            # "/**/"  -> 任意层级（含零层）目录
            if pattern[i:i + 4] == "/**/":
                out.append("/(?:.*/)?")
                i += 4
                continue
            # 结尾的 "/**" -> 可选的任意剩余路径（含零层）
            if pattern[i:] == "/**":
                out.append("(?:/.*)?")
                i = n
                continue
            out.append("/")
            i += 1
            continue

        if c == "*":
            j = i
            while j < n and pattern[j] == "*":
                j += 1
            star_count = j - i

            if star_count >= 2:
                # 开头的 "**/" -> 可选任意前缀目录
                if i == 0 and pattern[j:j + 1] == "/":
                    out.append("(?:.*/)?")
                    i = j + 1
                    continue
                # 整个 pattern 就是 "**"
                if i == 0 and j == n:
                    out.append(".*")
                    i = j
                    continue
                # 其它位置的 ** —— 跨 / 的任意匹配
                out.append(".*")
                i = j
                continue

            # 单个 * —— 不跨 /
            out.append("[^/]*")
            i = j
            continue

        if c == "?":
            out.append("[^/]")
            i += 1
            continue

        out.append(re.escape(c))
        i += 1

    return "".join(out)


def match(pattern: str, path: str) -> bool:
    """glob 风格的全路径匹配。"""
    rx = _cache.get(pattern)
    if rx is None:
        rx = re.compile(_translate(pattern) + r"\Z")
        _cache[pattern] = rx
    return rx.match(path) is not None
