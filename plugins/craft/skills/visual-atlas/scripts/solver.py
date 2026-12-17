"""Select a valid candidate without changing V8 tie-breaking."""

import itertools

import geometry
from layout import auto, grid, rect
from painting import paint
from routing import route
from scoring import evaluate
from styles import THEMES
from typography import prepare


def solve(d, theme, limit):
    best = None
    fail = []
    dx, dy = THEMES.get(theme, THEMES["classic"])["gapReduction"]
    for i, (g, h) in enumerate(
        [(64, 68), (96, 80), (120, 92), (44, 84), (76, 104), (156, 98)][:limit]
    ):
        try:
            mode = d.get("mode", "guided")
            if mode == "manual":
                nodes = {
                    n["id"]: dict(prepare(n, n["w"]), x=n["x"], y=n["y"])
                    for n in d["nodes"]
                }
            elif mode == "auto":
                nodes = auto(d, g, "RIGHT" if i % 2 == 0 else "DOWN")
            else:
                nodes = grid(d, g - dx, h - dy)
            for key, pos in d.get("layout", {}).get("locked", {}).items():
                nodes[key].update(x=pos[0], y=pos[1])
            for a, b in itertools.combinations(nodes.values(), 2):
                if geometry.overlap(rect(a), rect(b)):
                    raise ValueError("E202 节点重叠")
            for n in nodes.values():
                if n["x"] < 8 or n["x"] + n["w"] > 1172 or n["y"] < 86:
                    raise ValueError("E204 节点越界")
            edges = route(d, nodes)
            for e, l in zip(d.get("edges", []), edges):
                for k, t in [("from", 0), ("to", -1)]:
                    x, y, w, H = rect(nodes[e[k]])
                    a, b = l["points"][t]
                    if not (
                        x <= a <= x + w
                        and y <= b <= y + H
                        and (a in (x, x + w) or b in (y, y + H))
                    ):
                        raise ValueError("E210 箭头悬空")
            s = paint(d, nodes, edges, theme)
            score, crosses, detours = evaluate(d, nodes, edges, g)
            if best is None or best[0] > score:
                best = (score, s)
            if mode in ("manual", "auto") or (
                not crosses
                and not detours
                and (i >= 1 or all(len(e["points"]) == 2 for e in edges))
            ):
                break
        except ValueError as err:
            fail.append(str(err))
    if best is None:
        raise ValueError("; ".join(dict.fromkeys(fail)))
    return best[1]
