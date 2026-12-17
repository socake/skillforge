"""Port assignment and obstacle-aware orthogonal routing."""

import math

import geometry
from layout import rect
from typography import width


def port(n, side, shift=0):
    x, y, w, h = rect(n)
    return {
        "E": (x + w, y + h / 2 + shift),
        "W": (x, y + h / 2 + shift),
        "N": (x + w / 2 + shift, y),
        "S": (x + w / 2 + shift, y + h),
    }[side]


def route(d, nodes):
    out = []
    reserved = [rect(n) for n in nodes.values()]
    for group in d.get("groups", []):
        members = [nodes[i] for i in group["ids"]]
        reserved.append(
            (
                min(n["x"] for n in members) - 6,
                min(n["y"] for n in members) - 32,
                width(group["label"], 12.5, True) + 4,
                22,
            )
        )
    used = set()
    for idx, e in enumerate(d.get("edges", [])):
        a, b = (nodes[e[t]] for t in ("from", "to"))
        kind = e.get("kind", "sync")

        def candidates():
            if "points" in e and d.get("mode") == "manual":
                yield list(map(tuple, e["points"]))
                return
            dx = b["x"] - a["x"]
            dy = b["y"] - a["y"]
            hor = "EW" if dx > 0 else "WE"
            vert = "SN" if dy > 0 else "NS"
            choices = [
                hor,
                vert,
                hor[0] + vert[1],
                vert[0] + hor[1],
                "SS",
                "NN",
                "EE",
                "WW",
            ]
            if not dx:
                choices[0], choices[1] = choices[1], choices[0]
            for pair in (
                [e["ports"]]
                if "ports" in e
                else ["SS", "EE", "WW"] if e.get("via") else choices
            ):
                for shift in (0, -20, 20, -12, 12):
                    p = port(a, pair[0], shift)
                    q = port(b, pair[1], shift)
                    if p in used or q in used or p == q:
                        continue
                    x, y = p
                    X, Y = q
                    if pair[0] == pair[1]:
                        far = pair[0] in "ES"
                        axis = int(pair[0] in "NS")
                        vals = [
                            r[axis] + (r[axis + 2] if far else 0)
                            for r in map(rect, nodes.values())
                        ]
                        for step in (32, 52, 72):
                            z = max(vals) + step if far else min(vals) - step
                            if axis and far:
                                yield [
                                    p,
                                    (x, max(y, Y) + step),
                                    (X, max(y, Y) + step),
                                    q,
                                ]
                            yield (
                                [p, (x, z), (X, z), q]
                                if axis
                                else [p, (z, y), (z, Y), q]
                            )
                    elif pair in ("EW", "WE", "NS", "SN"):
                        if x == X or y == Y:
                            yield [p, q]
                        else:
                            for frac in (0.5, 0.25, 0.75):
                                z = x + (X - x) * frac
                                t = y + (Y - y) * frac
                                yield (
                                    [p, (z, y), (z, Y), q]
                                    if pair[0] in "EW"
                                    else [p, (x, t), (X, t), q]
                                )
                    else:
                        yield [p, (X, y) if pair[0] in "EW" else (x, Y), q]
            # Route around the outside of a row, including a return to the same column.
            if not e.get("ports"):
                for shift in (0, 14, -14, 22, -22):
                    for side in ("E", "W"):
                        p = port(a, side, shift)
                        q = port(b, side, -shift)
                        if p in used or q in used:
                            continue
                        x, y = p
                        X, Y = q
                        off = 20 if side == "E" else -20
                        for z in (
                            max(n["y"] + n["h"] for n in nodes.values()) + 32 + idx * 9,
                            max(y, Y) + 56,
                            min(y, Y) - 56,
                        ):
                            yield (
                                [
                                    p,
                                    (x + off, y),
                                    (x + off, z),
                                    (X + off, z),
                                    (X + off, Y),
                                    q,
                                ]
                                if x != X
                                else [p, (x + off, y), (x + off, Y), q]
                            )
                if e.get("via"):
                    for shift in (14, -14, 22, -22):
                        p = port(a, "S", shift)
                        q = port(b, "S", -shift)
                        if p in used or q in used:
                            continue
                        x, y = p
                        X, Y = q
                        z = max(y, Y) + 34
                        yield [p, (x, z), (X, z), q]

        label = e.get("label", "")
        for pts in candidates():
            if any(a == b for a, b in zip(pts, pts[1:])):
                continue
            if len(pts) < 2 or any(x < 12 or x > 1168 or y < 87 for x, y in pts):
                continue
            seg = list(zip(pts, pts[1:]))
            if any(math.dist(p, q) < 6 for p, q in seg) or geometry.collisions(
                [pts], reserved
            ):
                continue
            # Reject overlaid runs that would hide an opposite direction.
            if any(
                (
                    x == X == a == A
                    and min(max(y, Y), max(b, B)) > max(min(y, Y), min(b, B))
                )
                or (
                    y == Y == b == B
                    and min(max(x, X), max(a, A)) > max(min(x, X), min(a, A))
                )
                for (x, y), (X, Y) in seg
                for old in out
                for (a, b), (A, B) in zip(old["points"], old["points"][1:])
            ):
                continue
            at = None
            if label:
                w = width(label) + 8
                for (x, y), (X, Y) in sorted(seg, key=lambda s: -math.dist(*s)):
                    for tx, ty in (
                        [((x + X) / 2, y - 10), ((x + X) / 2, y + 20)]
                        if y == Y
                        else [
                            (x + w / 2 + 6, (y + Y) / 2 + 4),
                            (x - w / 2 - 6, (y + Y) / 2 + 4),
                        ]
                    ):
                        box = (tx - w / 2, ty - 14, w, 19)
                        if (
                            tx - w / 2 < 12
                            or tx + w / 2 > 1168
                            or ty < 106
                            or any(geometry.overlap(box, r, 3) for r in reserved)
                        ):
                            continue
                        if geometry.collisions(
                            [v["points"] for v in out] + [pts], [box]
                        ):
                            continue
                        at = (tx, ty)
                        reserved.append(box)
                        break
                    if at:
                        break
                if not at:
                    continue
            used.update([pts[0], pts[-1]])
            out.append(dict(points=pts, kind=kind, label=label, label_at=at))
            break
        else:
            raise ValueError(f'E203 无可用路由 {idx} {e["from"]} → {e["to"]}')
    return out
