"""把结构化数据渲染成内联 SVG 的图型函数。

只依赖标准库：这些图会被塞进单文件 HTML，任何外部图形库都会破坏
「离线可开、零外部请求」的交付约束。所有尺寸都换算成 viewBox 坐标，
根元素给 width="100%"，由容器负责横向滚动，窄屏不会撑破页面。

文字宽度的估算偏保守（CJK 1em、ASCII 0.55em），宁可多留白也不让
文字越过卡片边界。
"""

from __future__ import annotations

import itertools
import math
import sys
import re
from xml.sax.saxutils import escape

# 颜色走 CSS 变量并提供浅色兜底：内联进 atlas 时跟随 data-theme 切换，
# 单独把 SVG 存成文件打开时也不会变成透明黑洞。
_INK = "var(--atlas-ink, #192e36)"
_MUTED = "var(--atlas-muted, #526369)"
_LINE = "var(--atlas-line, #dce5e2)"
_ACCENT = "var(--atlas-accent, #265f53)"
_PAPER = "var(--atlas-paper, #ffffff)"
_DIAGRAM_BG = "var(--atlas-diagram-bg, #f6f8fb)"

_KIND = {
    "service": ("var(--atlas-node, #ffffff)", "var(--atlas-line, #d9e1e9)", "var(--atlas-ink, #1d3047)"),
    "db": ("var(--atlas-db-bg, #f9f3e7)", "var(--atlas-db-line, #b7a478)", "var(--atlas-ink, #1d3047)"),
    "external": ("var(--atlas-ext-bg, #f2edf8)", "var(--atlas-ext-line, #a38fb7)", "var(--atlas-ink, #1d3047)"),
    "store": ("var(--atlas-store-bg, #e8f3f0)", "var(--atlas-store-line, #7caaa0)", "var(--atlas-ink, #1d3047)"),
    "user": ("var(--atlas-ext-bg, #edf4fc)", "var(--atlas-ext-line, #7f9aba)", "var(--atlas-ink, #1d3047)"),
}

# 连线按语义分线型：同步实线、异步虚线、数据点线、管理控制橙实线。
# 单一调色板：连线、箭头、图例、canvas 共用一套色，避免同义不同色。
# 连线色跟主题走：深色底上原深蓝只有 2.8:1，换成提亮版本。
_EDGE = {
    "sync": ("var(--atlas-edge-sync, #426288)", ""),
    "async": ("var(--atlas-edge-async, #6e63a1)", "7 5"),
    "data": ("var(--atlas-edge-data, #337e72)", "2 4"),
    "control": ("var(--atlas-edge-control, #a36446)", ""),
    "danger": ("var(--atlas-edge-danger, #b4552f)", ""),
    "guide": ("var(--atlas-edge-guide, #a8b4c1)", "4 4"),
    "default": ("var(--atlas-edge-default, #71849a)", ""),
}

_TONE = {
    "ok": ("var(--atlas-ok, #2f7a52)", "var(--atlas-ok-bg, #e6f2ea)"),
    "success": ("var(--atlas-ok, #2f7a52)", "var(--atlas-ok-bg, #e6f2ea)"),
    "warn": ("var(--atlas-warn, #a86a12)", "var(--atlas-warn-bg, #fbf0dc)"),
    "warning": ("var(--atlas-warn, #a86a12)", "var(--atlas-warn-bg, #fbf0dc)"),
    "diff": ("var(--atlas-diff, #b4552f)", "var(--atlas-diff-bg, #fbe9e3)"),
    "unknown": ("var(--atlas-unknown, #6b7280)", "var(--atlas-unknown-bg, #eef0f3)"),
}

_FONT = "system-ui,-apple-system,PingFang SC,Microsoft YaHei,sans-serif"
_seq = itertools.count(1)

_TOKEN = re.compile(r"[A-Za-z0-9_./:%+\-]+|\s+|.", re.S)


def _num(value: float) -> str:
    """坐标只输出有限数字；出现 NaN 直接报错，避免坏图静默流到页面里。"""
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("SVG 坐标出现非有限值")
    text = f"{value:.1f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def _esc(value) -> str:
    return escape("" if value is None else str(value), {'"': "&quot;"})


def text_width(text, size: int) -> float:
    """估算字宽：CJK 按 1em，ASCII 按 0.55em。"""
    total = 0.0
    for ch in str(text):
        total += 0.55 if ord(ch) < 128 else 1.0
    return total * size


def _ellipsize(line: str, max_width: float, size: int) -> str:
    ellipsis = "…"
    if text_width(line + ellipsis, size) <= max_width + 0.5:
        return line + ellipsis
    while line and text_width(line + ellipsis, size) > max_width + 0.5:
        line = line[:-1]
    return line.rstrip() + ellipsis


def _wrap(text, max_width: float, size: int, max_lines: int = 2) -> list[str]:
    """按字符/单词混合贪心换行，超出 max_lines 时在末行加省略号。"""
    text = "" if text is None else str(text).strip()
    if not text or max_width <= 0:
        return []
    lines: list[str] = []
    current = ""
    for token in _TOKEN.findall(text):
        if token.isspace():
            if current:
                current += " "
            continue
        if text_width(current + token, size) <= max_width + 0.5:
            current += token
            continue
        if current:
            lines.append(current.rstrip())
            current = ""
        if text_width(token, size) <= max_width + 0.5:
            current = token
            continue
        chunk = ""
        for ch in token:
            if chunk and text_width(chunk + ch, size) > max_width + 0.5:
                lines.append(chunk)
                chunk = ch
            else:
                chunk += ch
        current = chunk
    if current:
        lines.append(current.rstrip())
    lines = [line for line in lines if line]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = _ellipsize(lines[-1], max_width, size)
        print(f"[visual-atlas] WARN 文本超出行数被截断：{text[:24]}…", file=sys.stderr)
    return lines


def _fit_one(text, max_width: float, size: int) -> str:
    text = "" if text is None else str(text)
    return text if text_width(text, size) <= max_width + 0.5 else _ellipsize(
        text, max_width, size
    )


def _text(x, y, content, size, fill, weight=400, anchor="middle", extra=""):
    return (
        f'<text x="{_num(x)}" y="{_num(y)}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}" {extra}>'
        f"{_esc(content)}</text>"
    )


def _node_geometry(label, sub=None):
    pad_x = 28
    label = "" if label is None else str(label)
    sub = "" if sub is None else str(sub)
    natural = max(text_width(label, 14), text_width(sub, 12))
    width = int(round(min(260, max(140, natural + pad_x))))
    label_lines = _wrap(label, width - pad_x, 15, 3)
    sub_lines = _wrap(sub, width - pad_x, 12.5, 1) if sub else []
    text_height = len(label_lines) * 21 + (len(sub_lines) * 17 + 4 if sub_lines else 0)
    height = max(52, text_height + 36)
    return width, height, label_lines, sub_lines


def _render_node(nid, box, fill=None, stroke=None, role="node", bar=None, kind=None):
    """box = (x, y, w, h, label_lines, sub_lines)。kind 决定底色与左侧色条。"""
    x, y, width, height, label_lines, sub_lines = box
    kind_fill, kind_stroke, kind_bar = _KIND.get(kind or "service", _KIND["service"])
    fill = fill or kind_fill
    stroke = stroke or kind_stroke
    bar = bar or kind_bar
    parts = [
        f'<g data-role="{role}" data-id="{_esc(nid)}">',
        f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(width)}" '
        f'height="{_num(height)}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.25"/>',
        f'<rect x="{_num(x)}" y="{_num(y)}" width="4" height="{_num(height)}" '
        f'rx="2" fill="{bar}"/>',
    ]
    block = len(label_lines) * 21 + (len(sub_lines) * 17 + 4 if sub_lines else 0)
    cursor = y + (height - block) / 2 + 14
    for line in label_lines:
        parts.append(_text(x + width / 2, cursor, line, 15, _INK, 700))
        cursor += 21
    if sub_lines:
        cursor += 16  # 4px 间距 + 12px 字号基线
        for line in sub_lines:
            parts.append(_text(x + width / 2, cursor, line, 12.5, _MUTED))
            cursor += 17
    parts.append("</g>")
    return "".join(parts)


def _markers(uid: str) -> str:
    """每种连线语义一个箭头，避免所有箭头都画成同一个灰色。"""
    out = []
    for kind, (color, _) in _EDGE.items():
        out.append(
            f'<marker id="{uid}-arrow-{kind}" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
        )
    return "".join(out)


def _legend(uid: str, kinds, x: float, y: float) -> str:
    """只画实际用到的线型，避免图例本身成为噪音。"""
    labels = {"sync": "同步调用", "async": "异步 / 回调", "data": "数据 / 文件", "control": "管理控制", "danger": "失败 / 冲突"}
    used = [k for k in ("sync", "async", "data", "control", "danger") if k in kinds]
    if not used:
        return ""
    parts = []
    cursor = x
    for kind in used:
        color, pattern = _EDGE[kind]
        dash = f' stroke-dasharray="{pattern}"' if pattern else ""
        parts.append(
            f'<line x1="{_num(cursor)}" y1="{_num(y)}" x2="{_num(cursor + 26)}" y2="{_num(y)}" '
            f'stroke="{color}" stroke-width="1.8"{dash}/>'
        )
        parts.append(_text(cursor + 33, y + 4, labels[kind], 12, _MUTED, 400, "start"))
        cursor += 33 + text_width(labels[kind], 12) + 24
    return "".join(parts)


def _target_shifts(edges, boxes) -> dict[int, float]:
    """同一目标的多条入边在目标顶边分散落点。"""
    buckets: dict[str, list[int]] = {}
    for index, edge in enumerate(edges):
        target = str(edge.get("to"))
        if target in boxes and str(edge.get("from")) != target:
            buckets.setdefault(target, []).append(index)
    shifts: dict[int, float] = {}
    for target, indexes in buckets.items():
        if len(indexes) < 2:
            continue
        width = boxes[target][2]
        span = min(56.0, max(0.0, width - 72) / (len(indexes) - 1))
        for slot, index in enumerate(indexes):
            shifts[index] = (slot - (len(indexes) - 1) / 2) * span
    return shifts


def _with_legend(uid: str, kinds, width: float, height: float, body: str):
    used = {str(k) for k in kinds if k and str(k) != "default"}
    if not used:
        return width, height, body
    height += 34
    body += _legend(uid, used, 24, height - 14)
    return width, height, body


def _svg(uid: str, title, width: float, height: float, body: str, subtitle=None, content_width=None) -> str:
    title = "" if title is None else str(title)
    width = max(width, text_width(title, 24) + 60, 1180)
    height = max(height, 112 if title else 60)
    if content_width and content_width < width - 48:
        dx = (width - content_width) / 2
        body = f'<g transform="translate({_num(dx)},0)">{body}</g>'
        if content_width < width * 0.6:
            print(
                f"[visual-atlas] WARN 图「{title}」内容宽 {content_width:.0f} / 画布 {width:.0f}"
                f"（{content_width / width:.0%}），低于 60%，请改用手排或增加内容",
                file=sys.stderr,
            )
    heading = _text(30, 37, title, 24, _INK, 700, "start") if title else ""
    heading += _text(31, 64, str(subtitle), 14, _MUTED, 400, "start") if subtitle else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_num(width)} '
        f'{_num(height)}" width="100%" role="img" aria-labelledby="{uid}-title" '
        f'font-family="{_FONT}">'
        f'<title id="{uid}-title">{_esc(title)}</title>'
        f"<defs>{_markers(uid)}</defs>"
        f'<rect x="0" y="0" width="{_num(width)}" height="{_num(height)}" rx="16" '
        f'fill="{_DIAGRAM_BG}"/>'
        f"{heading}{body}</svg>"
    )


def _rounded_path(points, radius=10.0) -> str:
    """把折线点列转成带圆角拐角的 path。"""
    if len(points) < 2:
        return ""
    def fmt(pt):
        return f"{_num(pt[0])},{_num(pt[1])}"
    d = [f"M{fmt(points[0])}"]
    for index in range(1, len(points) - 1):
        prev, cur, nxt = points[index - 1], points[index], points[index + 1]
        v1 = (cur[0] - prev[0], cur[1] - prev[1])
        v2 = (nxt[0] - cur[0], nxt[1] - cur[1])
        l1 = math.hypot(*v1) or 1
        l2 = math.hypot(*v2) or 1
        r = min(radius, l1 / 2, l2 / 2)
        a = (cur[0] - v1[0] / l1 * r, cur[1] - v1[1] / l1 * r)
        b = (cur[0] + v2[0] / l2 * r, cur[1] + v2[1] / l2 * r)
        d.append(f"L{fmt(a)}")
        d.append(f"Q{fmt(cur)} {fmt(b)}")
    d.append(f"L{fmt(points[-1])}")
    return "".join(d)


def _polyline(points, uid, dashed=False, kind=None):
    color, pattern = _EDGE.get(kind or "default", _EDGE["default"])
    if dashed and not pattern:
        pattern = "6 4"
    dash = f' stroke-dasharray="{pattern}"' if pattern else ""
    coords = " ".join(f"{_num(x)},{_num(y)}" for x, y in points)
    return (
        f'<polyline points="{coords}" fill="none" stroke="{color}" '
        f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
        f'{dash} marker-end="url(#{uid}-arrow-{_esc(kind or "default")})"/>'
    )


def _edge_label(x, y, content, color=None):
    y = y + 6
    return (
        f'<text x="{_num(x)}" y="{_num(y)}" font-size="12.5" fill="{color or _MUTED}" '
        f'text-anchor="middle" stroke="{_DIAGRAM_BG}" stroke-width="5" '
        f'paint-order="stroke" stroke-linejoin="round">{_esc(content)}</text>'
    )


def _route(source, target, offset=0.0, target_shift=0.0, obstacles=None):
    """正交连线：先出边、再走中轴、最后入边。

    返回 (折点列表, 标签锚点)。同层节点走水平中轴；跨层节点走层间
    横线，避免斜线穿过卡片。
    """
    x1, y1, w1, h1 = source[:4]
    x2, y2, w2, h2 = target[:4]
    scx, scy = x1 + w1 / 2, y1 + h1 / 2
    tcx, tcy = x2 + w2 / 2, y2 + h2 / 2
    tcx = tcx + target_shift  # 多条边汇入同一节点时分散落点，避免全部扎在中心
    # 同层两卡之间若夹着别的卡，直线会横穿实体（ER 实测），改走所有卡下方的通道。
    if abs(y1 - y2) < 1 and obstacles:
        lo, hi = sorted((scx, tcx))
        blocked = any(
            b[:4] != source[:4] and b[:4] != target[:4]
            and b[0] < hi - 4 and b[0] + b[2] > lo + 4
            and b[1] < y1 + h1 and b[1] + b[3] > y1
            for b in obstacles
        )
        if blocked:
            pass_y = max(b[1] + b[3] for b in obstacles) + 30
            return [(scx, y1 + h1), (scx, pass_y), (tcx, pass_y), (tcx, y2 + h2)], (
                (scx + tcx) / 2,
                pass_y - 6,
            )
    if y2 >= y1 + h1:  # 目标在下方
        start_y, end_y = y1 + h1, y2
        mid_y = (start_y + end_y) / 2 + offset
        if obstacles:
            lo, hi = min(scx, tcx), max(scx, tcx)
            blocked = any(
                b[:4] != source[:4] and b[:4] != target[:4]
                and b[0] - 4 < hi and b[0] + b[2] + 4 > lo
                and b[1] < end_y and b[1] + b[3] > start_y
                for b in obstacles
            )
            if blocked:
                # 竖直下落会穿过中间实体：统一从所有卡片下方绕行，再从目标底部进入。
                y_pass = max(b[1] + b[3] for b in obstacles) + 22
                return [(scx, start_y), (scx, y_pass), (tcx, y_pass), (tcx, y2 + h2)], (
                    (scx + tcx) / 2,
                    y_pass - 6,
                )
        return [(scx, start_y), (scx, mid_y), (tcx, mid_y), (tcx, end_y)], (
            (scx + tcx) / 2,
            mid_y - 6,
        )
    if y2 + h2 <= y1:  # 目标在上方
        start_y, end_y = y1, y2 + h2
        mid_y = (start_y + end_y) / 2 + offset
        return [(scx, start_y), (scx, mid_y), (tcx, mid_y), (tcx, end_y)], (
            (scx + tcx) / 2,
            mid_y - 6,
        )
    # 同一行：从侧边出入，水平中轴连接
    if tcx >= scx:
        start_x, end_x = x1 + w1, x2
        mid_x = (start_x + end_x) / 2 + offset
        return [(start_x, scy), (mid_x, scy), (mid_x, tcy), (end_x, tcy)], (
            mid_x,
            (scy + tcy) / 2 - 7,
        )
    start_x, end_x = x1, x2 + w2
    mid_x = (start_x + end_x) / 2 + offset
    return [(start_x, scy), (mid_x, scy), (mid_x, tcy), (end_x, tcy)], (
        mid_x,
        (scy + tcy) / 2 - 7,
    )


def _self_loop(box):
    x, y, width, height = box[:4]
    return [
        (x + width, y + height / 2 - 10),
        (x + width + 24, y + height / 2 - 10),
        (x + width + 24, y + height / 2 + 16),
        (x + width, y + height / 2 + 16),
    ]


def _edge_offsets(edges, boxes) -> dict[int, float]:
    """同一对起止行上的多条边各占一条横向通道，避免中轴线重叠。"""
    buckets: dict[tuple[int, int], list[int]] = {}
    for index, edge in enumerate(edges):
        source, target = str(edge.get("from")), str(edge.get("to"))
        if source not in boxes or target not in boxes or source == target:
            continue
        key = tuple(sorted((round(boxes[source][1]), round(boxes[target][1]))))
        buckets.setdefault(key, []).append(index)
    offsets: dict[int, float] = {}
    for indexes in buckets.values():
        for slot, index in enumerate(indexes):
            offsets[index] = (slot - (len(indexes) - 1) / 2) * 26
    return offsets


def _label_room(points) -> float:
    """标签可用宽度：同行看两卡之间，跨行看中段横线。"""
    if abs(points[0][1] - points[-1][1]) < 1:
        return max(56, abs(points[-1][0] - points[0][0]) - 12)
    horizontal = max(
        [
            abs(end[0] - start[0])
            for start, end in zip(points, points[1:])
            if abs(start[1] - end[1]) < 1
        ]
        or [0]
    )
    return max(160, min(240, horizontal - 8))


def _place_rows(items, row_of, sizes, margin=24, col_gap=40, row_gap=96, top=72):
    """把带行号的项目按行居中摆放，返回 id -> box 与总宽高。"""
    groups: dict[int, list[str]] = {}
    for item in items:
        nid = str(item["id"])
        groups.setdefault(int(row_of(item)), []).append(nid)
    row_keys = sorted(groups)
    row_widths = {
        key: sum(sizes[nid][0] for nid in ids) + col_gap * (len(ids) - 1)
        for key, ids in groups.items()
    }
    content_width = max(row_widths.values()) if row_widths else 320
    boxes: dict[str, tuple] = {}
    y = top
    for key in row_keys:
        ids = groups[key]
        row_height = max(sizes[nid][1] for nid in ids)
        x = margin + (content_width - row_widths[key]) / 2
        for nid in ids:
            width, height, label_lines, sub_lines = sizes[nid]
            boxes[nid] = (
                x,
                y + (row_height - height) / 2,
                width,
                height,
                label_lines,
                sub_lines,
            )
            x += width + col_gap
        y += row_height + row_gap
    total_height = y - row_gap + margin if boxes else top + 40
    return boxes, content_width + margin * 2, total_height


def layers(title, nodes: list[dict], edges: list[dict], groups: list[dict] | None = None) -> str:
    """分层架构图：按 layer 自上而下排布，正交箭头表示依赖。"""
    uid = f"layers{next(_seq)}"
    nodes = list(nodes or [])
    edges = list(edges or [])
    sizes = {
        str(node["id"]): _node_geometry(node.get("label", ""), node.get("sub"))
        for node in nodes
    }
    # 折行会把同一层的节点挤到两层之间，连线直接穿过中间节点（实测图 7 被压成
    # 4+2 两层后无法阅读），所以这里不做折行；需要收窄时由图声明减少每层节点数。
    boxes, width, height = _place_rows(
        nodes, lambda node: node.get("layer", 0), sizes, col_gap=72
    )
    body = []
    for group in groups or []:
        ids = [str(nid) for nid in group.get("ids", []) if str(nid) in boxes]
        if not ids:
            continue
        left = min(boxes[nid][0] for nid in ids) - 16
        top = min(boxes[nid][1] for nid in ids) - 26
        right = max(boxes[nid][0] + boxes[nid][2] for nid in ids) + 16
        bottom = max(boxes[nid][1] + boxes[nid][3] for nid in ids) + 16
        body.append(
            f'<g data-role="group" data-name="{_esc(group.get("label", ""))}">'
            f'<rect x="{_num(left)}" y="{_num(top)}" width="{_num(right - left)}" '
            f'height="{_num(bottom - top)}" rx="12" fill="none" stroke="{_LINE}" '
            f'stroke-dasharray="6 5"/>'
            f"{_text(left + 10, top + 18, group.get('label', ''), 12, _MUTED, 600, 'start')}"
            "</g>"
        )
    offsets = _edge_offsets(edges, boxes)
    shifts = _target_shifts(edges, boxes)
    for index, edge in enumerate(edges):
        source_id, target_id = str(edge.get("from")), str(edge.get("to"))
        if source_id not in boxes or target_id not in boxes:
            continue
        if source_id == target_id:
            points = _self_loop(boxes[source_id])
            label_at = (points[1][0] + 8, points[1][1] - 4)
        else:
            points, label_at = _route(
                boxes[source_id], boxes[target_id], offsets.get(index, 0.0),
                shifts.get(index, 0.0),
            )
        body.append(
            f'<g data-role="edge" data-from="{_esc(source_id)}" '
            f'data-to="{_esc(target_id)}">'
            f"{_polyline(points, uid, kind=edge.get('kind'))}"
        )
        if edge.get("label"):
            body.append(
                _edge_label(
                    label_at[0],
                    label_at[1],
                    _fit_one(edge["label"], _label_room(points), 12.5),
                    color=_EDGE.get(str(edge.get("kind") or "default"), _EDGE["default"])[0],
                )
            )
        body.append("</g>")
    for node in nodes:
        nid = str(node["id"])
        body.append(_render_node(nid, boxes[nid], kind=node.get("kind")))
    body = "".join(body)
    width, height, body = _with_legend(
        uid, {edge.get("kind") for edge in edges}, width, height, body
    )
    return _svg(uid, title, width, height, body, content_width=width - 2 * 24)


def sequence(title, actors: list[str], steps: list[tuple[str, str, str]]) -> str:
    """时序图：横向参与者、纵向消息。

    样式对齐参考图：参与者框 139×39、列距 192.6、生命线灰虚线 4 5、
    消息线宽 1.8、标签与线同色并带底色描边；`~` 前缀只表示返回消息，
    不改变线型（参考里返回消息与调用同为实线）。
    """
    uid = f"sequence{next(_seq)}"
    actors = [str(actor) for actor in (actors or [])]
    steps = list(steps or [])
    margin = 24
    actor_width = 139
    actor_height = 52
    gap = 54
    # 参与者少时列距固定会把图挤在左半屏（实测 3 名参与者只占 44%）。
    # 按目标占比反算列距，让时序图自己铺满画布。
    if len(actors) > 1:
        natural = actor_width * len(actors) + gap * (len(actors) - 1)
        target = 1180 * 0.72
        if natural < target:
            gap = (target - actor_width * len(actors)) / (len(actors) - 1)
    title_height = 74 if title else 0
    top = title_height + 26
    line_y = top + actor_height + 34
    row_gap = 30
    content_height = line_y + row_gap * len(steps) + 40
    content_width = actor_width * len(actors) + gap * max(0, len(actors) - 1)
    total_width = max(content_width + margin * 2, 1180)
    offset_x = (total_width - content_width) / 2
    centers: dict[str, float] = {}
    body = []
    x = offset_x
    for actor in actors:
        cx = x + actor_width / 2
        centers[actor] = cx
        body.append(
            f'<g data-role="actor" data-name="{_esc(actor)}">'
            f'<rect x="{_num(x)}" y="{_num(top)}" width="{_num(actor_width)}" '
            f'height="{_num(actor_height)}" rx="8" fill="var(--atlas-ext-bg, #edf4fc)" stroke="var(--atlas-ext-line, #7f9aba)" stroke-width="1.25"/>'
            f"{_text(cx, top + 31, _fit_one(actor, actor_width - 20, 15), 15, 'var(--atlas-ink, #1d3047)', 700)}"
            f'<line x1="{_num(cx)}" y1="{_num(top + actor_height)}" x2="{_num(cx)}" '
            f'y2="{_num(content_height - 20)}" stroke="#a8b4c1" stroke-width="1.8" '
            f'stroke-dasharray="4 5"/></g>'
        )
        x += actor_width + gap
    for index, step in enumerate(steps):
        parts = [str(part) for part in step]
        source, target, label = parts[:3]
        step_kind = parts[3] if len(parts) > 3 else "sync"
        if source not in centers or target not in centers:
            continue
        label = label[1:] if label.startswith("~") else label
        y = line_y + index * row_gap
        x1, x2 = centers[source], centers[target]
        color = _REF_COLOR.get(step_kind, _REF_COLOR["sync"])
        pattern = {"async": "7 5", "data": "2 4"}.get(step_kind, "")
        dash = f' stroke-dasharray="{pattern}"' if pattern else ""
        group = [
            f'<g data-role="message" data-from="{_esc(source)}" '
            f'data-to="{_esc(target)}">'
        ]
        if source == target:
            loop = [(x1, y - 8), (x1 + 26, y - 8), (x1 + 26, y + 10), (x1 + 3, y + 10)]
            coords = " ".join(f"{_num(px)},{_num(py)}" for px, py in loop)
            group.append(
                f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="1.8"'
                f'{dash} marker-end="url(#{uid}-arrow-{step_kind})"/>'
            )
            group.append(_text(x1 + 34, y - 2, _fit_one(label, 150, 12.5), 12.5, color, 400, "start"))
        else:
            group.append(
                f'<line x1="{_num(x1)}" y1="{_num(y)}" x2="{_num(x2)}" '
                f'y2="{_num(y)}" stroke="{color}" stroke-width="1.8"'
                f'{dash} marker-end="url(#{uid}-arrow-{step_kind})"/>'
            )
            available = max(140, abs(x2 - x1) - 24)
            group.append(
                _text(
                    (x1 + x2) / 2, y - 7,
                    _fit_one(label, available, 12.5), 12.5, color, 400, "middle",
                    extra=f'paint-order="stroke" stroke="var(--atlas-diagram-bg, #f8fafc)" stroke-width="5" stroke-linejoin="round"',
                )
            )
        group.append("</g>")
        body.append("".join(group))
    body.append(_legend(uid, {str(step[3]) for step in steps if len(step) > 3}, margin, content_height - 14))
    return _svg(uid, title, total_width, content_height, "".join(body), content_width=content_width)


def state_machine(
    title, states: list[dict], transitions: list[dict]
) -> str:
    """状态机图：状态是持久状态，边是触发事件；tone 决定状态色。"""
    uid = f"state{next(_seq)}"
    states = list(states or [])
    transitions = list(transitions or [])
    count = len(states)
    if count <= 1:
        columns = 1
    elif count <= 3:
        columns = count
    elif count == 4:
        columns = 2
    else:
        columns = 3
    sizes = {}
    for state in states:
        width, height, lines, _ = _node_geometry(state.get("label", ""))
        width = int(round(min(220, max(120, width))))
        lines = _wrap(state.get("label", ""), width - 28, 14, 2)
        sizes[str(state["id"])] = (width, max(48, len(lines) * 19 + 20), lines, [])
    row_of = {
        str(state["id"]): index // columns for index, state in enumerate(states)
    }
    boxes, width, height = _place_rows(
        states, lambda state: row_of[str(state["id"])], sizes, col_gap=96, row_gap=88
    )
    body = []
    offsets = _edge_offsets(transitions, boxes)
    shifts = _target_shifts(transitions, boxes)
    for index, transition in enumerate(transitions):
        source_id, target_id = str(transition.get("from")), str(transition.get("to"))
        if source_id not in boxes or target_id not in boxes:
            continue
        if source_id == target_id:
            points = _self_loop(boxes[source_id])
            label_at = (points[1][0] + 8, points[1][1] - 4)
        else:
            points, label_at = _route(
                boxes[source_id], boxes[target_id], offsets.get(index, 0.0),
                shifts.get(index, 0.0),
            )
        body.append(
            f'<g data-role="transition" data-from="{_esc(source_id)}" '
            f'data-to="{_esc(target_id)}">'
            f"{_polyline(points, uid, kind=transition.get('kind'))}"
        )
        if transition.get("label"):
            body.append(
                _edge_label(
                    label_at[0],
                    label_at[1],
                    _fit_one(transition["label"], _label_room(points), 12.5),
                    color=_EDGE.get(str(transition.get("kind") or "default"), _EDGE["default"])[0],
                )
            )
        body.append("</g>")
    for state in states:
        nid = str(state["id"])
        stroke, fill = _TONE.get(str(state.get("tone", "")), (_LINE, _PAPER))
        body.append(
            _render_node(
                nid, boxes[nid], fill=fill, stroke=stroke, role="state", bar=stroke
            )
        )
    body = "".join(body)
    width, height, body = _with_legend(
        uid, {transition.get("kind") for transition in transitions}, width, height, body
    )
    return _svg(uid, title, width, height, body, content_width=width - 2 * 24)


def er(title, entities: list[dict], relations: list[dict]) -> str:
    """实体关系图：实体卡片 + 带基数标注的正交关系线。"""
    uid = f"er{next(_seq)}"
    entities = list(entities or [])
    relations = list(relations or [])
    count = len(entities)
    columns = 2 if count <= 6 else 3
    sizes = {}
    for entity in entities:
        name = str(entity.get("name", ""))
        fields = [str(field) for field in entity.get("fields", [])]
        widest = max([text_width(name, 14)] + [text_width(f, 12) for f in fields])
        width = int(round(min(260, max(168, widest + 32))))
        height = 46 + len(fields) * 20
        sizes[name] = (width, height, name, fields)
    explicit = any("column" in e for e in entities)
    if explicit:
        columns = max(int(e.get("column", 0)) for e in entities) + 1
    rows = (count + columns - 1) // columns if count else 0
    row_gap = 80
    margin = 24
    col_gap = 110
    # 显式列时按列分组、组内保序；否则按声明顺序切成等宽行。
    grid: dict[int, list[dict]] = {}
    if explicit:
        for entity in entities:
            grid.setdefault(int(entity.get("column", 0)), []).append(entity)
        rows = max(len(v) for v in grid.values()) if grid else 0
    content_width = 0
    for row in range(rows):
        if explicit:
            row_items = [grid[c][row] for c in sorted(grid) if row < len(grid[c])]
        else:
            row_items = entities[row * columns : (row + 1) * columns]
        if not row_items:
            continue
        content_width = max(
            content_width,
            sum(sizes[str(e["name"])][0] for e in row_items) + col_gap * (len(row_items) - 1),
        )
    boxes = {}
    y = 72
    col_x = {}
    if explicit:
        cursor_x = margin + max(0.0, (1180 - 2 * margin - content_width) / 2)
        for c in sorted(grid):
            col_x[c] = cursor_x
            cursor_x += max(sizes[str(e["name"])][0] for e in grid[c]) + col_gap
    for row in range(rows):
        if explicit:
            ids = [grid[c][row] for c in sorted(grid) if row < len(grid[c])]
        else:
            ids = entities[row * columns : (row + 1) * columns]
        row_width = sum(sizes[str(e["name"])][0] for e in ids) + col_gap * (
            len(ids) - 1
        )
        x = margin + (content_width - row_width) / 2
        row_height = max(sizes[str(e["name"])][1] for e in ids)
        for entity in ids:
            name = str(entity["name"])
            width_, height_, _, _ = sizes[name]
            boxes[name] = (x, y, width_, height_, [], [])
            x += width_ + col_gap
        y += row_height + row_gap
    body = []
    # 画布固定 1180，内容不足时整体右移居中，避免所有图左对齐造成视觉不齐。
    shift_x = max(0.0, (CANVAS_WIDTH - (content_width + margin * 2)) / 2)
    if shift_x:
        boxes = {
            nid: (b[0] + shift_x, b[1], b[2], b[3], b[4], b[5]) for nid, b in boxes.items()
        }
    offsets = _edge_offsets(relations, boxes)
    shifts = _target_shifts(relations, boxes)
    for index, relation in enumerate(relations):
        source, target = str(relation.get("from")), str(relation.get("to"))
        if source not in boxes or target not in boxes:
            continue
        if source == target:
            points = _self_loop(boxes[source])
            label_at = (points[1][0] + 8, points[1][1] - 4)
        else:
            points, label_at = _route(
                boxes[source], boxes[target], offsets.get(index, 0.0),
                shifts.get(index, 0.0), obstacles=list(boxes.values()),
            )
            if relation.get("label_at"):
                label_at = tuple(relation["label_at"])
        body.append(
            f'<g data-role="relation" data-from="{_esc(source)}" '
            f'data-to="{_esc(target)}">'
            f"{_polyline(points, uid, kind=relation.get('kind'))}"
        )
        if relation.get("label"):
            body.append(
                _edge_label(
                    label_at[0],
                    label_at[1],
                    _fit_one(relation["label"], _label_room(points), 12.5),
                    color=_EDGE.get(str(relation.get("kind") or "default"), _EDGE["default"])[0],
                )
            )
        cardinality = relation.get("cardinality")
        if cardinality:
            end = points[-1]
            previous = points[-2]
            direction = 1 if end[0] >= previous[0] else -1
            # 绕行线从卡片底部进入时，末端贴着卡片，基数落点会压住字段；
            # 这种情况把基数放到中段标签下方。
            bypass = label_at[1] > end[1] - 30
            cx = (label_at[0] + 46) if bypass else (end[0] - direction * 48)
            cy = (label_at[1] - 12) if bypass else (end[1] - 8)
            body.append(
                _text(
                    cx,
                    cy,
                    str(cardinality),
                    12,
                    _ACCENT,
                    700,
                )
            )
        body.append("</g>")
    for entity in entities:
        name = str(entity["name"])
        _entity_fill, _entity_stroke, _entity_title = _KIND.get(
            str(entity.get("kind") or "service"), _KIND["service"]
        )
        ex, ey, ew, eh, _, _ = boxes[name]
        fields = sizes[name][3]
        body.append(
            f'<g data-role="entity" data-name="{_esc(name)}">'
            f'<rect x="{_num(ex)}" y="{_num(ey)}" width="{_num(ew)}" '
            f'height="{_num(eh)}" rx="8" fill="{_entity_fill}" stroke="{_entity_stroke}" stroke-width="1.25"/>'
            f"{_text(ex + 16, ey + 26, _fit_one(name, ew - 32, 14), 14, _entity_title, 700, 'start')}"
            f'<line x1="{_num(ex)}" y1="{_num(ey + 36)}" x2="{_num(ex + ew)}" '
            f'y2="{_num(ey + 36)}" stroke="{_LINE}" stroke-width="1.25"/>'
        )
        cursor = ey + 56
        for field in fields:
            body.append(
                _text(
                    ex + 16,
                    cursor,
                    _fit_one(field, ew - 32, 12),
                    12,
                    _MUTED,
                    400,
                    "start",
                )
            )
            cursor += 20
        body.append("</g>")
    return _svg(uid, title, content_width + margin * 2, y - row_gap + margin + 80, "".join(body), content_width=content_width)


def swimlane(title, lanes: list[str], steps: list[dict]) -> str:
    """泳道图：每条泳道一个责任主体，按 order 从左到右串联步骤。"""
    uid = f"swimlane{next(_seq)}"
    lanes = [str(lane) for lane in (lanes or [])]
    steps = sorted(steps or [], key=lambda step: int(step.get("order", 0)))
    margin = 24
    label_width = int(
        round(min(200, max(110, max([text_width(lane, 14) for lane in lanes] or [0]) + 32)))
    )
    step_widths = [
        int(round(min(220, max(96, text_width(step.get("label", ""), 14) + 28))))
        for step in steps
    ]
    gap = 28
    lane_height = 64
    title_height = 48 if title else 0
    top = title_height + margin
    steps_width = sum(step_widths) + gap * max(0, len(steps) - 1)
    content_width = label_width + 24 + steps_width
    total_width = max(content_width + margin * 2, 560)
    if content_width + margin * 2 > 1180:
        print(
            f"[visual-atlas] WARN 泳道图「{title}」内容宽 {content_width + margin * 2:.0f} 超过 1180，"
            "请拆分步骤或缩短文案",
            file=sys.stderr,
        )
    total_height = top + lane_height * len(lanes) + margin
    body = []
    for index, lane in enumerate(lanes):
        y = top + index * lane_height
        fill = _PAPER if index % 2 == 0 else _DIAGRAM_BG
        body.append(
            f'<g data-role="lane" data-name="{_esc(lane)}" data-index="{index}">'
            f'<rect x="{_num(margin)}" y="{_num(y)}" width="{_num(total_width - margin * 2)}" '
            f'height="{_num(lane_height)}" fill="{fill}" stroke="{_LINE}"/>'
            f'<line x1="{_num(margin + label_width)}" y1="{_num(y)}" '
            f'x2="{_num(margin + label_width)}" y2="{_num(y + lane_height)}" '
            f'stroke="{_LINE}"/>'
            f"{_text(margin + label_width / 2, y + lane_height / 2 + 5, _fit_one(lane, label_width - 20, 14), 14, _ACCENT, 700)}"
            f"</g>"
        )
    boxes = []
    x = margin + label_width + 24
    for step, step_width in zip(steps, step_widths):
        lane_index = min(max(int(step.get("lane", 0)), 0), max(0, len(lanes) - 1))
        y = top + lane_index * lane_height + (lane_height - 40) / 2
        boxes.append((x, y, step_width, 40))
        body.append(
            f'<g data-role="step" data-lane="{lane_index}" '
            f'data-order="{_esc(step.get("order", 0))}">'
            f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(step_width)}" '
            f'height="40" rx="8" fill="{_PAPER}" stroke="{_LINE}"/>'
            f"{_text(x + step_width / 2, y + 25, _fit_one(step.get('label', ''), step_width - 20, 14), 14, _INK, 600)}"
            f"</g>"
        )
        x += step_width + gap
    for index in range(len(boxes) - 1):
        points, _ = _route(boxes[index], boxes[index + 1])
        body.append(
            f'<g data-role="flow" data-index="{index}">'
            f"{_polyline(points, uid)}</g>"
        )
    return _svg(uid, title, total_width, total_height, "".join(body), content_width=content_width)


_REF_COLOR = {kind: color for kind, (color, _) in _EDGE.items()}
CANVAS_WIDTH = 1180

_REF_FILL = {
    "service": ("var(--atlas-node, #ffffff)", "var(--atlas-line, #7f9aba)"),
    "success": ("#e6f2ea", "#2f7a52"),
    "warning": ("#fbf0dc", "#c99a3f"),
    "danger": ("#fbe9e3", "#c96a52"),
    "info": ("#edf4fc", "#7f9aba"),
    "muted": ("#f1f4f7", "#a8b4c1"),
    "db": ("var(--atlas-db-bg, #f9f3e7)", "var(--atlas-db-line, #b7a478)"),
    "external": ("var(--atlas-ext-bg, #f2edf8)", "var(--atlas-ext-line, #a38fb7)"),
    "store": ("var(--atlas-store-bg, #e8f3f0)", "var(--atlas-store-line, #7caaa0)"),
    "user": ("var(--atlas-ext-bg, #edf4fc)", "var(--atlas-ext-line, #7f9aba)"),
}


def canvas(title, subtitle, width, height, nodes, edges, groups=None, legend_kinds=None):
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
            f'height="{_num(group["h"])}" rx="12" fill="{group.get("fill", "#ffffff")}" '
            f'stroke="{group.get("stroke", "#a8b4c1")}" stroke-width="1.25" stroke-dasharray="5 4"/>'
            f"{_text(group['x'] + 13, group['y'] + 23, group.get('label', ''), 12.5, 'var(--atlas-muted, #415870)', 700, 'start')}"
            "</g>"
        )
    for node in nodes:
        fill, stroke = _REF_FILL.get(str(node.get("kind") or "service"), _REF_FILL["service"])
        x, y, w, h = node["x"], node["y"], node["w"], node["h"]
        label = str(node.get("label", ""))
        sub = node.get("sub")
        cy = y + h / 2
        title_y = cy - (8 if sub else 0) + 4
        parts = [
            f'<g data-role="node" data-id="{_esc(node.get("id", label))}">',
            f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" rx="8" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.25"/>',
            _text(x + w / 2, title_y, _fit_one(label, w - 20, 15), 15, "var(--atlas-ink, #1d3047)", 700),
        ]
        if sub:
            parts.append(_text(x + w / 2, title_y + 21, _fit_one(sub, w - 20, 12.5), 12.5, "var(--atlas-muted, #40546a)"))
        parts.append("</g>")
        body.append("".join(parts))
    for edge in edges:
        kind = str(edge.get("kind") or "sync")
        color = _REF_COLOR.get(kind, _REF_COLOR["sync"])
        pattern = {"async": "7 5", "data": "2 4", "guide": "4 4"}.get(kind, "")
        dash = f' stroke-dasharray="{pattern}"' if pattern else ""
        points = edge["points"]
        coords = " ".join(f"{_num(px)},{_num(py)}" for px, py in points)
        marker = "" if edge.get("arrow") is False else (
            f' marker-end="url(#{uid}-arrow-{_esc(kind if kind in _EDGE else "default")})"'
        )
        body.append(
            f'<polyline points="{coords}" stroke="{color}" stroke-width="1.8" fill="none" '
            f'stroke-linecap="round" stroke-linejoin="round"{dash}{marker}/>'
        )
        if edge.get("label"):
            lx, ly = edge.get("label_at") or points[len(points) // 2]
            body.append(_edge_label(lx, ly - 6, edge["label"], color=color))
    if legend_kinds:
        labels = {"sync": "同步调用", "async": "异步 / 回调", "data": "数据 / 文件",
                  "control": "管理控制", "danger": "失败 / 冲突"}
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
                f'stroke-width="1.8" fill="none"{dash}/>'
            )
            body.append(_text(cursor + 43, y + 4, labels[kind], 12, "var(--atlas-muted, #40546a)", 400, "start"))
            cursor += 43 + text_width(labels[kind], 12) + 28
    inner = "".join(body)
    head = _text(30, 37, title, 24, "var(--atlas-ink, #1d3047)", 700, "start")
    sub = _text(31, 64, subtitle, 14, "var(--atlas-muted, #4d6076)", 400, "start") if subtitle else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_num(width)} {_num(height)}" '
        f'width="100%" role="img" aria-labelledby="{uid}-title" font-family="{_FONT}">'
        f'<title id="{uid}-title">{_esc(title)}</title>'
        f"<defs>{_markers(uid)}</defs>"
        f'<rect x="0" y="0" width="{_num(width)}" height="{_num(height)}" rx="16" '
        f'fill="var(--atlas-diagram-bg, #f8fafc)" stroke="var(--atlas-line, #d9e1e9)" stroke-width="1.25"/>'
        f"{head}{sub}{inner}</svg>"
    )
