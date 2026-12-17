from __future__ import annotations

from styles import TOKENS

from .common import (
    _ACCENT,
    _EDGE,
    _KIND,
    _LINE,
    _MUTED,
    CANVAS_WIDTH,
    _edge_label,
    _edge_offsets,
    _esc,
    _fit_one,
    _label_room,
    _num,
    _polyline,
    _route,
    _self_loop,
    _seq,
    _svg,
    _target_shifts,
    _text,
    text_width,
)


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
            sum(sizes[str(e["name"])][0] for e in row_items)
            + col_gap * (len(row_items) - 1),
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
            nid: (b[0] + shift_x, b[1], b[2], b[3], b[4], b[5])
            for nid, b in boxes.items()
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
                boxes[source],
                boxes[target],
                offsets.get(index, 0.0),
                shifts.get(index, 0.0),
                obstacles=list(boxes.values()),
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
                    color=_EDGE.get(
                        str(relation.get("kind") or "default"), _EDGE["default"]
                    )[0],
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
            f'height="{_num(eh)}" rx="{TOKENS["nodeRadius"]}" fill="{_entity_fill}" stroke="{_entity_stroke}" stroke-width="{TOKENS["stroke"]}"/>'
            f"{_text(ex + 16, ey + 26, _fit_one(name, ew - 32, 14), 14, _entity_title, 700, 'start')}"
            f'<line x1="{_num(ex)}" y1="{_num(ey + 36)}" x2="{_num(ex + ew)}" '
            f'y2="{_num(ey + 36)}" stroke="{_LINE}" stroke-width="{TOKENS["stroke"]}"/>'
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
    return _svg(
        uid,
        title,
        content_width + margin * 2,
        y - row_gap + margin + 80,
        "".join(body),
        content_width=content_width,
    )
