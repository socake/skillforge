from __future__ import annotations

from styles import COLORS, TOKENS, expand

from .common import _REF_COLOR, _esc, _fit_one, _legend, _num, _seq, _svg, _text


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
            f'height="{_num(actor_height)}" rx="{TOKENS["nodeRadius"]}" fill="var(--atlas-ext-bg, {COLORS["app"]})" stroke="var(--atlas-ext-line, {COLORS["app-border"]})" stroke-width="{TOKENS["stroke"]}"/>'
            f"{_text(cx, top + 31, _fit_one(actor, actor_width - 20, 15), 15, expand('var(--atlas-ink, @title@)'), 700)}"
            f'<line x1="{_num(cx)}" y1="{_num(top + actor_height)}" x2="{_num(cx)}" '
            f'y2="{_num(content_height - 20)}" stroke="{COLORS["edge-guide"]}" stroke-width="{TOKENS["edgeWidth"]}" '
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
                f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="{TOKENS["edgeWidth"]}"'
                f'{dash} marker-end="url(#{uid}-arrow-{step_kind})"/>'
            )
            group.append(
                _text(
                    x1 + 34,
                    y - 2,
                    _fit_one(label, 150, 12.5),
                    12.5,
                    color,
                    400,
                    "start",
                )
            )
        else:
            group.append(
                f'<line x1="{_num(x1)}" y1="{_num(y)}" x2="{_num(x2)}" '
                f'y2="{_num(y)}" stroke="{color}" stroke-width="{TOKENS["edgeWidth"]}"'
                f'{dash} marker-end="url(#{uid}-arrow-{step_kind})"/>'
            )
            available = max(140, abs(x2 - x1) - 24)
            group.append(
                _text(
                    (x1 + x2) / 2,
                    y - 7,
                    _fit_one(label, available, 12.5),
                    12.5,
                    color,
                    400,
                    "middle",
                    extra=f'paint-order="stroke" stroke="var(--atlas-diagram-bg, {COLORS["panel"]})" stroke-width="5" stroke-linejoin="round"',
                )
            )
        group.append("</g>")
        body.append("".join(group))
    body.append(
        _legend(
            uid,
            {str(step[3]) for step in steps if len(step) > 3},
            margin,
            content_height - 14,
        )
    )
    return _svg(
        uid,
        title,
        total_width,
        content_height,
        "".join(body),
        content_width=content_width,
    )
