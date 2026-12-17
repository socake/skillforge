"""Grid and ELK placement, before edge routing."""

import itertools
import json
import subprocess
from pathlib import Path

from typography import prepare

HERE = Path(__file__).resolve().parent


def rows(d, ids):
    l = d.get("layout", {})
    if "rows" in l:
        r = l["rows"]
    elif "backbone" in l:
        main = l["backbone"]
        r = [main]
        cols = [l.get("below", {}).get(i, []) for i in main]
        r += list(itertools.zip_longest(*cols))
    else:
        k = min(len(ids), 4)
        r = [ids[i : i + k] for i in range(0, len(ids), k)]
    if sorted(x for row in r for x in row if x is not None) != sorted(ids):
        raise ValueError("E102 rows 必须恰好覆盖每个节点一次")
    return r


def grid(d, gap, space):
    by = {n["id"]: n for n in d["nodes"]}
    r = rows(d, list(by))
    k = max(map(len, r))
    w = min(266, (1040 - (k - 1) * gap) // k)
    if w < 108:
        raise ValueError("E201 列数过多，请拆图")
    gap = max(gap, (760 - k * w) / max(k - 1, 1))
    left = (1180 - (w + gap) * k + gap) / 2
    y = 158 if d.get("groups") else 122
    out = {}
    for row in r:
        line = [(j, prepare(by[i], w)) for j, i in enumerate(row) if i is not None]
        h = max((n["h"] for _, n in line), default=0)
        for j, n in line:
            out[n["id"]] = dict(n, x=left + j * (w + gap), y=y, h=h)
        y += h + space
    return out


def rect(n):
    return tuple(n[k] for k in ("x", "y", "w", "h"))


def auto(d, gap, direction):
    ns = [prepare(n, 174) for n in d["nodes"]]
    data = dict(nodes=ns, edges=d.get("edges", []), gap=gap, direction=direction)
    res = json.loads(
        subprocess.check_output(
            ["node", str(HERE / "elk.cjs")], input=json.dumps(data).encode(), timeout=12
        )
    )
    if res["width"] > 1100:
        raise ValueError("E220 ELK 超宽")
    pos = {x["id"]: x for x in res["children"]}
    if res["width"] < 730 and len(ns) > 1:
        xs = [n["x"] for n in res["children"]]
        if min(xs) == max(xs):
            raise ValueError("E220 ELK 单列过窄，请使用 guided")
        for n in res["children"]:
            n["x"] = 12 + 590 * (n["x"] - min(xs)) / (max(xs) - min(xs))
        res["width"] = 788
    return {
        n["id"]: dict(
            n,
            x=pos[n["id"]]["x"] + (1180 - res["width"]) / 2,
            y=pos[n["id"]]["y"] + 142,
        )
        for n in ns
    }
