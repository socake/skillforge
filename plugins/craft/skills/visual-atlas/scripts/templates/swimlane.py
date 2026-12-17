from __future__ import annotations

import sys

from styles import TOKENS

from .common import (
    _ACCENT,
    _DIAGRAM_BG,
    _INK,
    _LINE,
    _PAPER,
    _esc,
    _fit_one,
    _num,
    _polyline,
    _route,
    _seq,
    _svg,
    _text,
    text_width,
)


def swimlane(title, lanes: list[str], steps: list[dict]) -> str:
    """泳道图：每条泳道一个责任主体，按 order 从左到右串联步骤。"""
    uid = f"swimlane{next(_seq)}"
    lanes = [str(lane) for lane in (lanes or [])]
    steps = sorted(steps or [], key=lambda step: int(step.get("order", 0)))
    margin = 24
    label_width = int(
        round(
            min(
                200, max(110, max([text_width(lane, 14) for lane in lanes] or [0]) + 32)
            )
        )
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
            f'height="40" rx="{TOKENS["nodeRadius"]}" fill="{_PAPER}" stroke="{_LINE}"/>'
            f"{_text(x + step_width / 2, y + 25, _fit_one(step.get('label', ''), step_width - 20, 14), 14, _INK, 600)}"
            f"</g>"
        )
        x += step_width + gap
    for index in range(len(boxes) - 1):
        points, _ = _route(boxes[index], boxes[index + 1])
        body.append(
            f'<g data-role="flow" data-index="{index}">' f"{_polyline(points, uid)}</g>"
        )
    return _svg(
        uid,
        title,
        total_width,
        total_height,
        "".join(body),
        content_width=content_width,
    )
