"""V8 penalties. Lower is better, ties retain the first candidate."""

import math


def evaluate(d, nodes, edges, g):
    seg = [(p, q) for e in edges for p, q in zip(e["points"], e["points"][1:])]
    crosses = sum(
        min(x, X) < u < max(x, X) and min(v, V) < y < max(v, V)
        for (x, y), (X, Y) in seg
        for (u, v), (U, V) in seg
        if y == Y and u == U
    )
    detours = sum(
        len(l["points"]) > 2
        and (
            nodes[e["from"]]["y"] == nodes[e["to"]]["y"]
            or nodes[e["from"]]["x"] == nodes[e["to"]]["x"]
        )
        and not e.get("via")
        for l, e in zip(edges, d.get("edges", []))
    )
    score = (
        40 * detours
        + 100 * crosses
        + sum(math.dist(p, q) / 80 + 5 for p, q in seg)
        + sum(n["h"] / 30 for n in nodes.values())
        + abs(g - 64) / 16
    )
    return score, crosses, detours
