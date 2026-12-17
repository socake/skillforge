"""Stable semantic entrypoint and V8 re-exports."""

import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

import svg
from layout import auto as auto
from layout import grid as grid
from layout import rect as rect
from layout import rows as rows
from painting import paint as paint
from routing import port as port
from routing import route as route
from solver import solve as solve
from templates.time_axis import time_axis
from typography import FONTS as FONTS
from typography import font as font
from typography import prepare as prepare
from typography import width as width
from typography import wrap as wrap

HERE = Path(__file__).resolve().parent
validator = Draft202012Validator(json.loads((HERE / "diagram.schema.json").read_text()))


def check(d):
    validator.validate(d)
    if d.get("version", 1) != 1:
        raise ValueError("不支持的版本")
    if d.get("mode") == "template":
        return
    if d.get("mode") != "manual" and any("points" in e for e in d.get("edges", [])):
        raise ValueError("points 仅用于 manual")
    if not d.get("nodes"):
        raise ValueError("E101 缺少节点")
    if any(not n["label"].strip() for n in d["nodes"]):
        raise ValueError("E101 空节点名称")
    ids = [n["id"] for n in d["nodes"]]
    if len(set(ids)) != len(ids):
        raise ValueError("E101 重复 ID")
    for e in d.get("edges", []):
        if e["from"] not in ids or e["to"] not in ids:
            raise ValueError("E101 未知端点")
    for g in d.get("groups", []):
        if set(g["ids"]) - set(ids):
            raise ValueError("E101 未知分组成员")


def template(d):
    t = d["type"]
    if t == "sequence":
        return svg.sequence(d["title"], d["actors"], d["steps"])
    if t == "swimlane":
        return svg.swimlane(d["title"], d["lanes"], d["steps"])
    if t == "state":
        return svg.state_machine(d["title"], d["states"], d["transitions"])
    if t == "er":
        return svg.er(d["title"], d["entities"], d["relations"])
    if t not in ("timeline", "waterfall"):
        raise ValueError("未知模板")
    return time_axis(d)


def render(d, theme="classic", limit=6):
    check(d)
    s = template(d) if d.get("mode") == "template" else solve(d, theme, limit)
    return re.sub(
        r"((?:canvas|state|seq|sequence|er|swimlane|layers)\d+)(?=-)", "va", s
    )
