from __future__ import annotations

from styles import TOKENS

from .common import (
    _EDGE,
    _LINE,
    _MUTED,
    _edge_label,
    _edge_offsets,
    _esc,
    _fit_one,
    _label_room,
    _node_geometry,
    _num,
    _place_rows,
    _polyline,
    _render_node,
    _route,
    _self_loop,
    _seq,
    _svg,
    _target_shifts,
    _text,
    _with_legend,
)


def layers(
    title, nodes: list[dict], edges: list[dict], groups: list[dict] | None = None
) -> str:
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
            f'height="{_num(bottom - top)}" rx="{TOKENS["groupRadius"]}" fill="none" stroke="{_LINE}" '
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
                boxes[source_id],
                boxes[target_id],
                offsets.get(index, 0.0),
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
                    color=_EDGE.get(
                        str(edge.get("kind") or "default"), _EDGE["default"]
                    )[0],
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
