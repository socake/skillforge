import itertools
import math
import re
import sys
from xml.sax.saxutils import escape

from styles import TOKENS, expand

# 颜色走 CSS 变量并提供浅色兜底：内联进 atlas 时跟随 data-theme 切换，
# 单独把 SVG 存成文件打开时也不会变成透明黑洞。
_INK = expand("var(--atlas-ink, @ink@)")
_MUTED = expand("var(--atlas-muted, @muted@)")
_LINE = expand("var(--atlas-line, @line@)")
_ACCENT = expand("var(--atlas-accent, @accent@)")
_PAPER = expand("var(--atlas-paper, @paper@)")
_DIAGRAM_BG = expand("var(--atlas-diagram-bg, @diagram-bg@)")

_KIND = {
    "service": (
        expand("var(--atlas-node, @paper@)"),
        expand("var(--atlas-line, @border@)"),
        expand("var(--atlas-ink, @title@)"),
    ),
    "db": (
        expand("var(--atlas-db-bg, @db-bg@)"),
        expand("var(--atlas-db-line, @db-line@)"),
        expand("var(--atlas-ink, @title@)"),
    ),
    "external": (
        expand("var(--atlas-ext-bg, @ext-bg@)"),
        expand("var(--atlas-ext-line, @ext-line@)"),
        expand("var(--atlas-ink, @title@)"),
    ),
    "store": (
        expand("var(--atlas-store-bg, @store-bg@)"),
        expand("var(--atlas-store-line, @store-line@)"),
        expand("var(--atlas-ink, @title@)"),
    ),
    "user": (
        expand("var(--atlas-ext-bg, @app@)"),
        expand("var(--atlas-ext-line, @app-border@)"),
        expand("var(--atlas-ink, @title@)"),
    ),
}

# 连线按语义分线型：同步实线、异步虚线、数据点线、管理控制橙实线。
# 单一调色板：连线、箭头、图例、canvas 共用一套色，避免同义不同色。
# 连线色跟主题走：深色底上原深蓝只有 2.8:1，换成提亮版本。
_EDGE = {
    "sync": (expand("var(--atlas-edge-sync, @edge-sync@)"), ""),
    "async": (expand("var(--atlas-edge-async, @edge-async@)"), "7 5"),
    "data": (expand("var(--atlas-edge-data, @edge-data@)"), "2 4"),
    "control": (expand("var(--atlas-edge-control, @edge-control@)"), ""),
    "danger": (expand("var(--atlas-edge-danger, @diff@)"), ""),
    "guide": (expand("var(--atlas-edge-guide, @edge-guide@)"), "4 4"),
    "default": (expand("var(--atlas-edge-default, @edge-default@)"), ""),
}

_TONE = {
    "ok": (expand("var(--atlas-ok, @ok@)"), expand("var(--atlas-ok-bg, @ok-bg@)")),
    "success": (expand("var(--atlas-ok, @ok@)"), expand("var(--atlas-ok-bg, @ok-bg@)")),
    "warn": (
        expand("var(--atlas-warn, @warn@)"),
        expand("var(--atlas-warn-bg, @warn-bg@)"),
    ),
    "warning": (
        expand("var(--atlas-warn, @warn@)"),
        expand("var(--atlas-warn-bg, @warn-bg@)"),
    ),
    "diff": (
        expand("var(--atlas-diff, @diff@)"),
        expand("var(--atlas-diff-bg, @diff-bg@)"),
    ),
    "unknown": (
        expand("var(--atlas-unknown, @unknown@)"),
        expand("var(--atlas-unknown-bg, @unknown-bg@)"),
    ),
}

_FONT = TOKENS["font"]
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
    return (
        text
        if text_width(text, size) <= max_width + 0.5
        else _ellipsize(text, max_width, size)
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
        f'height="{_num(height)}" rx="{TOKENS["nodeRadius"]}" fill="{fill}" stroke="{stroke}" stroke-width="{TOKENS["stroke"]}"/>',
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
    labels = {
        "sync": "同步调用",
        "async": "异步 / 回调",
        "data": "数据 / 文件",
        "control": "管理控制",
        "danger": "失败 / 冲突",
    }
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
            f'stroke="{color}" stroke-width="{TOKENS["edgeWidth"]}"{dash}/>'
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


def _svg(
    uid: str,
    title,
    width: float,
    height: float,
    body: str,
    subtitle=None,
    content_width=None,
) -> str:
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
    heading += (
        _text(31, 64, str(subtitle), 14, _MUTED, 400, "start") if subtitle else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_num(width)} '
        f'{_num(height)}" width="100%" role="img" aria-labelledby="{uid}-title" '
        f'font-family="{_FONT}">'
        f'<title id="{uid}-title">{_esc(title)}</title>'
        f"<defs>{_markers(uid)}</defs>"
        f'<rect x="0" y="0" width="{_num(width)}" height="{_num(height)}" rx="{TOKENS["panelRadius"]}" '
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
        f'stroke-width="{TOKENS["edgeWidth"]}" stroke-linecap="round" stroke-linejoin="round"'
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
            b[:4] != source[:4]
            and b[:4] != target[:4]
            and b[0] < hi - 4
            and b[0] + b[2] > lo + 4
            and b[1] < y1 + h1
            and b[1] + b[3] > y1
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
                b[:4] != source[:4]
                and b[:4] != target[:4]
                and b[0] - 4 < hi
                and b[0] + b[2] + 4 > lo
                and b[1] < end_y
                and b[1] + b[3] > start_y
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


_REF_COLOR = {kind: color for kind, (color, _) in _EDGE.items()}
CANVAS_WIDTH = TOKENS["width"]

_REF_FILL = {
    "service": (
        expand("var(--atlas-node, @paper@)"),
        expand("var(--atlas-line, @app-border@)"),
    ),
    "success": (expand("@ok-bg@"), expand("@ok@")),
    "warning": (expand("@warn-bg@"), expand("@warning@")),
    "danger": (expand("@diff-bg@"), expand("@error@")),
    "info": (expand("@app@"), expand("@app-border@")),
    "muted": (expand("@neutral@"), expand("@edge-guide@")),
    "db": (
        expand("var(--atlas-db-bg, @db-bg@)"),
        expand("var(--atlas-db-line, @db-line@)"),
    ),
    "external": (
        expand("var(--atlas-ext-bg, @ext-bg@)"),
        expand("var(--atlas-ext-line, @ext-line@)"),
    ),
    "store": (
        expand("var(--atlas-store-bg, @store-bg@)"),
        expand("var(--atlas-store-line, @store-line@)"),
    ),
    "user": (
        expand("var(--atlas-ext-bg, @app@)"),
        expand("var(--atlas-ext-line, @app-border@)"),
    ),
}
