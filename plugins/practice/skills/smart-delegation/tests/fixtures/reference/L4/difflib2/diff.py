"""基于 LCS 的最小行级 diff（不使用 difflib）。"""


def _lcs_matrix(a, b):
    n, m = len(a), len(b)
    # dp[i][j] = a[i:] 与 b[j:] 的 LCS 长度
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        row = dp[i]
        nxt = dp[i + 1]
        ai = a[i]
        for j in range(m - 1, -1, -1):
            if ai == b[j]:
                row[j] = nxt[j + 1] + 1
            else:
                down = nxt[j]
                right = row[j + 1]
                row[j] = down if down >= right else right
    return dp


def _ops_for_middle(a, b, base):
    """对已剥掉公共前后缀的 a/b 求最小编辑，base 是起始索引偏移。"""
    ops = []
    pos = base

    if not a and not b:
        return ops
    if not a:
        for line in b:
            ops.append(("insert", pos, line))
            pos += 1
        return ops
    if not b:
        for line in a:
            ops.append(("delete", pos, line))
        return ops

    dp = _lcs_matrix(a, b)
    i = j = 0
    n, m = len(a), len(b)
    while i < n and j < m:
        if a[i] == b[j]:
            i += 1
            j += 1
            pos += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            # 删除 a[i]：删除后其余行前移，pos 不变
            ops.append(("delete", pos, a[i]))
            i += 1
        else:
            ops.append(("insert", pos, b[j]))
            j += 1
            pos += 1
    while i < n:
        ops.append(("delete", pos, a[i]))
        i += 1
    while j < m:
        ops.append(("insert", pos, b[j]))
        j += 1
        pos += 1
    return ops


def make_diff(a, b):
    """返回按顺序应用即可把 a 变成 b 的最小 op 列表。

    op 为 ("delete", index, line) 或 ("insert", index, line)，
    index 是该 op 应用时刻工作列表中的位置。
    """
    a = list(a)
    b = list(b)

    # 剥掉公共前缀/后缀，缩小 LCS 规模（不影响最小性）
    start = 0
    limit = min(len(a), len(b))
    while start < limit and a[start] == b[start]:
        start += 1

    end = 0
    while end < (limit - start) and a[len(a) - 1 - end] == b[len(b) - 1 - end]:
        end += 1

    mid_a = a[start:len(a) - end]
    mid_b = b[start:len(b) - end]
    return _ops_for_middle(mid_a, mid_b, start)
