# 解析 logfmt 行

_SPECIAL = set('()=<>~"')


def _unescape(raw):
    out = []
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch == "\\" and i + 1 < len(raw):
            nxt = raw[i + 1]
            out.append({"n": "\n", "t": "\t", "r": "\r"}.get(nxt, nxt))
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _read_quoted(s, i):
    """s[i] == '"'，返回 (value, next_index)。"""
    i += 1
    buf = []
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s):
            buf.append(ch)
            buf.append(s[i + 1])
            i += 2
            continue
        if ch == '"':
            i += 1
            break
        buf.append(ch)
        i += 1
    return _unescape("".join(buf)), i


def parse(line):
    """解析一行 logfmt：`k=v k2="v with space"`，空值 `c=` 得到 ""。"""
    rec = {}
    if line is None:
        return rec
    s = line.strip("\n").strip("\r")
    i = 0
    n = len(s)
    while i < n:
        if s[i].isspace():
            i += 1
            continue
        # 读 key（到 '=' 或空白为止）
        start = i
        while i < n and not s[i].isspace() and s[i] != "=":
            i += 1
        key = s[start:i]
        if not key:
            i += 1
            continue
        if i < n and s[i] == "=":
            i += 1
            if i < n and s[i] == '"':
                value, i = _read_quoted(s, i)
            else:
                vstart = i
                while i < n and not s[i].isspace():
                    i += 1
                value = _unescape(s[vstart:i])
        else:
            # 裸 key，无 '='
            value = ""
        rec[key] = value
    return rec


def parse_lines(lines):
    """批量解析，跳过空行。"""
    out = []
    for line in lines or ():
        if line is None:
            continue
        if not line.strip():
            continue
        out.append(parse(line))
    return out


# --- 查询表达式的词法分析（供 query.py 使用） ---

WORD = "WORD"
STR = "STR"
OP = "OP"
PUNC = "PUNC"


def tokenize(expr):
    """把查询表达式切成 (kind, value) 列表。"""
    tokens = []
    s = expr or ""
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch.isspace():
            i += 1
            continue
        if ch in "()":
            tokens.append((PUNC, ch))
            i += 1
            continue
        if ch in "=~":
            tokens.append((OP, ch))
            i += 1
            continue
        if ch in "<>":
            if i + 1 < n and s[i + 1] == "=":
                tokens.append((OP, ch + "="))
                i += 2
            else:
                tokens.append((OP, ch))
                i += 1
            continue
        if ch == '"':
            value, i = _read_quoted(s, i)
            tokens.append((STR, value))
            continue
        start = i
        while i < n and not s[i].isspace() and s[i] not in _SPECIAL:
            i += 1
        if i == start:  # 兜底，避免死循环
            i += 1
            continue
        tokens.append((WORD, s[start:i]))
    return tokens
