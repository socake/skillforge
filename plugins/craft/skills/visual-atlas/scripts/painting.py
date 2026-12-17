"""Paint semantic nodes and their group envelopes."""

import geometry
import svg
from layout import rect
from styles import COLORS, TOKENS, expand, finish
from typography import width


def paint(d, nodes, edges, theme):
    from xml.sax.saxutils import escape

    groups = []
    for g in d.get("groups", []):
        members = [nodes[i] for i in g["ids"]]
        x = min(n["x"] for n in members) - 18
        y = min(n["y"] for n in members) - 40
        right = max(n["x"] + n["w"] for n in members) + 18
        bottom = max(n["y"] + n["h"] for n in members) + 18
        if any(
            geometry.overlap((x, y, right - x, bottom - y), rect(n))
            for i, n in nodes.items()
            if i not in g["ids"]
        ):
            raise ValueError("E215 分组包含无关节点")
        if (
            y < 86
            or x < 8
            or right > 1172
            or width(g["label"], 12.5, True) > right - x - 24
        ):
            raise ValueError("E216 分组标题或边界越界")
        groups.append(
            dict(
                label=g["label"],
                x=x,
                y=y,
                w=right - x,
                h=bottom - y,
                stroke=COLORS["store-line"],
            )
        )
    h = (
        max(
            [n["y"] + n["h"] + 24 for n in nodes.values()]
            + [y for e in edges for x, y in e["points"]]
        )
        + 74
    )
    base = svg.canvas(
        d["title"],
        d.get("subtitle", ""),
        TOKENS["width"],
        h,
        [],
        edges,
        groups,
        sorted({e["kind"] for e in edges}),
    )
    for k, v in d.get("legend", {}).items():
        old = {
            "sync": "同步调用",
            "async": "异步 / 回调",
            "data": "数据 / 文件",
            "control": "管理控制",
            "danger": "失败 / 冲突",
        }[k]
        base = base.replace(">" + old + "</text>", ">" + escape(v) + "</text>")
    boxes = []
    for i, n in nodes.items():
        x, y, w, H = rect(n)
        fill, stroke = svg._REF_FILL[n.get("kind", "info")]
        if n.get("kind", "info") == "info":
            fill, stroke = expand("var(--va-app,@app@)"), expand(
                "var(--va-border,@app-border@)"
            )
        boxes.append(
            f'<g data-role="node" data-id="{escape(i, {chr(34):"&quot;"})}"><rect x="{x}" y="{y}" width="{w}" height="{H}" rx="{TOKENS["nodeRadius"]}" fill="{fill}" stroke="{stroke}" stroke-width="{TOKENS["stroke"]}"/>'
        )
        for j, (s, size, weight) in enumerate(n["lines"]):
            boxes.append(
                svg._text(
                    x + w / 2,
                    y + H / 2 + (j - (len(n["lines"]) - 1) / 2) * 21 + size * 0.35,
                    s,
                    size,
                    svg._INK if weight == 700 else svg._MUTED,
                    weight,
                )
            )
        boxes.append("</g>")
    base = base.replace("</svg>", "".join(boxes) + "</svg>").replace(
        svg._FONT, TOKENS["cjk"] + "," + svg._FONT
    )
    return finish(base, theme)
