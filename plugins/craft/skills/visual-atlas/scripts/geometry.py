"""SVG geometry in viewBox units. Never treat unsupported transforms as clean."""

import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vendor.svg.path import Close, Line, Move, parse_path


def overlap(a, b, pad=0):
    x, y, w, h = a
    X, Y, W, H = b
    return min(x + w, X + W) > max(x, X) - pad and min(y + h, Y + H) > max(y, Y) - pad


def hit(a, b, r, inset=0.01):
    x, y, w, h = r
    lo, hi = 0.0, 1.0
    for p, q, left, right in zip(
        a, b, (x + inset, y + inset), (x + w - inset, y + h - inset)
    ):
        if p == q:
            if not left <= p <= right:
                return False
        else:
            u, v = sorted(((left - p) / (q - p), (right - p) / (q - p)))
            lo, hi = max(lo, u), min(hi, v)
            if lo > hi:
                return False
    return True


def paths(d):
    for seg in parse_path(d):
        if isinstance(seg, Move):
            continue
        n = (
            1
            if isinstance(seg, (Line, Close))
            else max(8, math.ceil(seg.length(error=0.001) * 2))
        )
        yield [(z.real, z.imag) for z in (seg.point(i / n) for i in range(n + 1))]


def shapes(src):
    root = ET.fromstring(src)
    rects = []
    lines = []
    issues = []

    def walk(el, role=""):
        tag = el.tag.split("}")[-1]
        if tag in ("defs", "marker", "clipPath"):
            return
        role = el.get("data-role", role)
        if el.get("transform"):
            issues.append("transform 需浏览器复核")

        def vals(names):
            return tuple(float(el.get(k, 0)) for k in names.split())

        if tag == "rect":
            r = vals("x y width height")
            if (role in ("node", "actor", "entity", "state", "step") and r[2] > 4) or (
                not role
                and 2 < r[2] < float(root.get("viewBox").split()[2]) - 1
                and r[3] >= 24
                and not el.get("stroke-dasharray")
                and el.get("rx") != "12"
            ):
                rects.append(r)
        elif tag == "line":
            lines.append([vals("x1 y1"), vals("x2 y2")])
        elif tag == "polyline":
            nums = list(
                map(float, re.split("[, ]+", " ".join(el.get("points").split())))
            )
            lines.append(list(zip(nums[::2], nums[1::2])))
        elif tag == "path" and el.get("d"):
            lines.extend(paths(el.get("d")))
        for child in el:
            walk(child, role)

    walk(root)
    return rects, lines, issues


def collisions(lines, rects):
    return [
        (i, j)
        for i, line in enumerate(lines)
        for j, r in enumerate(rects)
        if any(hit(a, b, r) for a, b in zip(line, line[1:]))
    ]
