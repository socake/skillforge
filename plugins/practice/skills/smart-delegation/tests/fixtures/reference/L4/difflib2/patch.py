class PatchError(Exception):
    """补丁无法应用：索引越界，或 delete 的内容与实际不符。"""


def apply_diff(a, ops):
    """按列表顺序依次应用 ops，返回新列表；不修改入参 a。"""
    cur = list(a)
    for op in ops or ():
        try:
            kind, index, line = op
        except (TypeError, ValueError):
            raise PatchError("malformed op: %r" % (op,))

        if not isinstance(index, int) or isinstance(index, bool):
            raise PatchError("index must be an int: %r" % (index,))

        if kind == "delete":
            if index < 0 or index >= len(cur):
                raise PatchError(
                    "delete index out of range: %d (len=%d)" % (index, len(cur))
                )
            if cur[index] != line:
                raise PatchError(
                    "context mismatch at %d: expected %r, found %r"
                    % (index, line, cur[index])
                )
            del cur[index]
        elif kind == "insert":
            if index < 0 or index > len(cur):
                raise PatchError(
                    "insert index out of range: %d (len=%d)" % (index, len(cur))
                )
            cur.insert(index, line)
        else:
            raise PatchError("unknown op kind: %r" % (kind,))
    return cur
