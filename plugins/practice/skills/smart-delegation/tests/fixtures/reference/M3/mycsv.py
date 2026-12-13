def parse_csv(text):
    """把 CSV 文本解析成 list[list[str]]。

    按 RFC4180 解析：
    - 双引号包裹的字段里，逗号和换行是字面内容
    - 字段内的 "" 表示一个字面双引号
    - 空字段保留为 ""
    - 结尾换行不产生空行；\\r\\n 和 \\n 都算行分隔
    """
    if text is None:
        return []

    rows = []
    field = []
    row = []
    # 当前行是否已经"开始"（消费过任何字符 / 分隔符），
    # 用来保证结尾的换行不会多产生一个空行
    pending = False
    in_quotes = False

    i = 0
    n = len(text)
    while i < n:
        ch = text[i]

        if in_quotes:
            if ch == '"':
                # 连续两个双引号 -> 一个字面双引号
                if i + 1 < n and text[i + 1] == '"':
                    field.append('"')
                    i += 2
                    continue
                in_quotes = False
                i += 1
                continue
            field.append(ch)
            i += 1
            continue

        if ch == '"':
            in_quotes = True
            pending = True
            i += 1
            continue

        if ch == ',':
            row.append("".join(field))
            field = []
            pending = True
            i += 1
            continue

        if ch == '\r' or ch == '\n':
            # \r\n 当作一个分隔符
            if ch == '\r' and i + 1 < n and text[i + 1] == '\n':
                i += 1
            row.append("".join(field))
            field = []
            rows.append(row)
            row = []
            pending = False
            i += 1
            continue

        field.append(ch)
        pending = True
        i += 1

    # 收尾：只有当最后一行确实有内容（或有过分隔符/引号）时才落盘，
    # 这样结尾换行不会产生多余空行
    if pending or field:
        row.append("".join(field))
        rows.append(row)

    return rows
