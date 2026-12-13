from .parser import OP, PUNC, STR, WORD, parse, tokenize

__all__ = ["query", "parse"]


class _Cmp:
    __slots__ = ("field", "op", "value")

    def __init__(self, field, op, value):
        self.field = field
        self.op = op
        self.value = value

    def eval(self, rec):
        # 字段缺失 -> 任何比较都不匹配
        if self.field not in rec:
            return False
        actual = rec[self.field]
        op = self.op
        if op == "=":
            return actual == self.value
        if op == "~":
            return self.value in actual
        # 数值比较：任一侧非数字都算不匹配，不抛异常
        try:
            left = float(actual)
            right = float(self.value)
        except (TypeError, ValueError):
            return False
        if op == ">":
            return left > right
        if op == "<":
            return left < right
        if op == ">=":
            return left >= right
        if op == "<=":
            return left <= right
        return False


class _Not:
    __slots__ = ("child",)

    def __init__(self, child):
        self.child = child

    def eval(self, rec):
        return not self.child.eval(rec)


class _And:
    __slots__ = ("left", "right")

    def __init__(self, left, right):
        self.left = left
        self.right = right

    def eval(self, rec):
        return self.left.eval(rec) and self.right.eval(rec)


class _Or:
    __slots__ = ("left", "right")

    def __init__(self, left, right):
        self.left = left
        self.right = right

    def eval(self, rec):
        return self.left.eval(rec) or self.right.eval(rec)


class _True:
    def eval(self, rec):
        return True


class _Parser:
    """优先级：NOT > AND > OR。"""

    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def next(self):
        tok = self.peek()
        if tok is None:
            raise ValueError("unexpected end of expression")
        self.i += 1
        return tok

    def _keyword(self, word):
        tok = self.peek()
        return tok is not None and tok[0] == WORD and tok[1].upper() == word

    def parse(self):
        node = self.parse_or()
        if self.peek() is not None:
            raise ValueError("unexpected token: %r" % (self.peek()[1],))
        return node

    def parse_or(self):
        node = self.parse_and()
        while self._keyword("OR"):
            self.next()
            node = _Or(node, self.parse_and())
        return node

    def parse_and(self):
        node = self.parse_not()
        while self._keyword("AND"):
            self.next()
            node = _And(node, self.parse_not())
        return node

    def parse_not(self):
        if self._keyword("NOT"):
            self.next()
            return _Not(self.parse_not())
        return self.parse_atom()

    def parse_atom(self):
        tok = self.peek()
        if tok is not None and tok == (PUNC, "("):
            self.next()
            node = self.parse_or()
            closing = self.peek()
            if closing != (PUNC, ")"):
                raise ValueError("missing closing parenthesis")
            self.next()
            return node
        kind, field = self.next()
        if kind not in (WORD, STR):
            raise ValueError("expected field name, got %r" % (field,))
        op_tok = self.next()
        if op_tok[0] != OP:
            raise ValueError("expected comparison operator, got %r" % (op_tok[1],))
        val_tok = self.next()
        if val_tok[0] not in (WORD, STR):
            raise ValueError("expected value, got %r" % (val_tok[1],))
        return _Cmp(field, op_tok[1], val_tok[1])


def _compile(expr):
    tokens = tokenize(expr)
    if not tokens:
        return _True()
    return _Parser(tokens).parse()


def query(lines, expr):
    """见 README。返回匹配的 dict 列表。"""
    node = _compile(expr)
    out = []
    for line in lines or ():
        if line is None:
            continue
        if isinstance(line, dict):
            rec = line
        else:
            if not line.strip():
                continue
            rec = parse(line)
        if node.eval(rec):
            out.append(rec)
    return out
