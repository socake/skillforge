from __future__ import annotations

from styles import COLORS, TOKENS, expand

from .common import (
    _EDGE,
    _FONT,
    _REF_COLOR,
    _REF_FILL,
    CANVAS_WIDTH,
    _edge_label,
    _esc,
    _fit_one,
    _markers,
    _num,
    _seq,
    _text,
    text_width,
)


def canvas(
    title, subtitle, width, height, nodes, edges, groups=None, legend_kinds=None
):
    """手工坐标画布：节点/分组/连线全部由调用方给绝对坐标。

    自动布局只能保证「不重叠」，做不出参考图那种按语义排布的走向，
    所以门面图（上下文/全景）用这个函数手排，结构图仍走 layers/er/state_machine。
    """
    uid = f"canvas{next(_seq)}"
    width = max(width, CANVAS_WIDTH)
    body = []
    for group in groups or []:
        body.append(
            f'<g data-role="group" data-name="{_esc(group.get("label", ""))}">'
            f'<rect x="{_num(group["x"])}" y="{_num(group["y"])}" width="{_num(group["w"])}" '
            f'height="{_num(group["h"])}" rx="{TOKENS["groupRadius"]}" fill="{group.get("fill", COLORS["paper"])}" '
            f'stroke="{group.get("stroke", COLORS["edge-guide"])}" stroke-width="{TOKENS["stroke"]}" stroke-dasharray="5 4"/>'
            f"{_text(group['x'] + 13, group['y'] + 23, group.get('label', ''), 12.5, expand('var(--atlas-muted, @group@)'), 700, 'start')}"
            "</g>"
        )
    for node in nodes:
        fill, stroke = _REF_FILL.get(
            str(node.get("kind") or "service"), _REF_FILL["service"]
        )
        x, y, w, h = node["x"], node["y"], node["w"], node["h"]
        label = str(node.get("label", ""))
        sub = node.get("sub")
        cy = y + h / 2
        title_y = cy - (8 if sub else 0) + 4
        parts = [
            f'<g data-role="node" data-id="{_esc(node.get("id", label))}">',
            f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" rx="{TOKENS["nodeRadius"]}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{TOKENS["stroke"]}"/>',
            _text(
                x + w / 2,
                title_y,
                _fit_one(label, w - 20, 15),
                15,
                expand("var(--atlas-ink, @title@)"),
                700,
            ),
        ]
        if sub:
            parts.append(
                _text(
                    x + w / 2,
                    title_y + 21,
                    _fit_one(sub, w - 20, 12.5),
                    12.5,
                    expand("var(--atlas-muted, @caption@)"),
                )
            )
        parts.append("</g>")
        body.append("".join(parts))
    for edge in edges:
        kind = str(edge.get("kind") or "sync")
        color = _REF_COLOR.get(kind, _REF_COLOR["sync"])
        pattern = {"async": "7 5", "data": "2 4", "guide": "4 4"}.get(kind, "")
        dash = f' stroke-dasharray="{pattern}"' if pattern else ""
        points = edge["points"]
        coords = " ".join(f"{_num(px)},{_num(py)}" for px, py in points)
        marker = (
            ""
            if edge.get("arrow") is False
            else (
                f' marker-end="url(#{uid}-arrow-{_esc(kind if kind in _EDGE else "default")})"'
            )
        )
        body.append(
            f'<polyline points="{coords}" stroke="{color}" stroke-width="{TOKENS["edgeWidth"]}" fill="none" '
            f'stroke-linecap="round" stroke-linejoin="round"{dash}{marker}/>'
        )
        if edge.get("label"):
            lx, ly = edge.get("label_at") or points[len(points) // 2]
            body.append(_edge_label(lx, ly - 6, edge["label"], color=color))
    if legend_kinds:
        labels = {
            "sync": "同步调用",
            "async": "异步 / 回调",
            "data": "数据 / 文件",
            "control": "管理控制",
            "danger": "失败 / 冲突",
        }
        cursor = 32
        y = height - 22
        for kind in ["sync", "async", "data", "control", "danger"]:
            if kind not in legend_kinds:
                continue
            color = _REF_COLOR[kind]
            pattern = {"async": "7 5", "data": "2 4"}.get(kind, "")
            dash = f' stroke-dasharray="{pattern}"' if pattern else ""
            body.append(
                f'<polyline points="{cursor},{y} {cursor + 34},{y}" stroke="{color}" '
                f'stroke-width="{TOKENS["edgeWidth"]}" fill="none"{dash}/>'
            )
            body.append(
                _text(
                    cursor + 43,
                    y + 4,
                    labels[kind],
                    12,
                    expand("var(--atlas-muted, @caption@)"),
                    400,
                    "start",
                )
            )
            cursor += 43 + text_width(labels[kind], 12) + 28
    inner = "".join(body)
    head = _text(30, 37, title, 24, expand("var(--atlas-ink, @title@)"), 700, "start")
    sub = (
        _text(
            31, 64, subtitle, 14, expand("var(--atlas-muted, @subtitle@)"), 400, "start"
        )
        if subtitle
        else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_num(width)} {_num(height)}" '
        f'width="100%" role="img" aria-labelledby="{uid}-title" font-family="{_FONT}">'
        f'<title id="{uid}-title">{_esc(title)}</title>'
        f"<defs>{_markers(uid)}</defs>"
        f'<rect x="0" y="0" width="{_num(width)}" height="{_num(height)}" rx="{TOKENS["panelRadius"]}" '
        f'fill="var(--atlas-diagram-bg, {COLORS["panel"]})" stroke="var(--atlas-line, {COLORS["border"]})" stroke-width="{TOKENS["stroke"]}"/>'
        f"{head}{sub}{inner}</svg>"
    )
