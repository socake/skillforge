from __future__ import annotations

from .common import (
    _EDGE,
    _LINE,
    _PAPER,
    _TONE,
    _edge_label,
    _edge_offsets,
    _esc,
    _fit_one,
    _label_room,
    _node_geometry,
    _place_rows,
    _polyline,
    _render_node,
    _route,
    _self_loop,
    _seq,
    _svg,
    _target_shifts,
    _with_legend,
    _wrap,
)


def state_machine(title, states: list[dict], transitions: list[dict]) -> str:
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
    row_of = {str(state["id"]): index // columns for index, state in enumerate(states)}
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
                boxes[source_id],
                boxes[target_id],
                offsets.get(index, 0.0),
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
                    color=_EDGE.get(
                        str(transition.get("kind") or "default"), _EDGE["default"]
                    )[0],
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
