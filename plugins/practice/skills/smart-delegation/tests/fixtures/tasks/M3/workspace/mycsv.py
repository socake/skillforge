def parse_csv(text):
    """把 CSV 文本解析成 list[list[str]]。"""
    rows = []
    for line in text.split("\n"):
        if not line:
            continue
        rows.append(line.split(","))
    return rows
