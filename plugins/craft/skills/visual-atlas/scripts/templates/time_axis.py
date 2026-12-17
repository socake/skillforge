"""Shared timeline and waterfall scale."""

from styles import COLORS, TOKENS

from . import common as svg
from .canvas import canvas


def time_axis(d):
    spans = d["spans"]
    start = min(s["start"] for s in spans)
    end = max(s["end"] for s in spans)
    if end <= start or any(s["end"] < s["start"] for s in spans):
        raise ValueError("时间区间无效")
    base = canvas(
        d["title"], d["subtitle"], TOKENS["width"], 150 + len(spans) * 48, [], []
    )
    parts = []
    for i, s in enumerate(spans):
        x = 270 + 710 * (s["start"] - start) / (end - start)
        w = 710 * (s["end"] - s["start"]) / (end - start)
        y = 115 + 48 * i
        parts.extend(
            [
                svg._text(32, y + 15, s["label"], 14, svg._INK, 400, "start"),
                f'<rect data-role="bar" x="{x}" y="{y}" width="{max(1,w)}" height="20" rx="4" fill="{COLORS["bar"]}"/>',
                svg._text(
                    1000,
                    y + 15,
                    f"{s['start']} – {s['end']}",
                    12.5,
                    svg._INK,
                    400,
                    "start",
                ),
            ]
        )
    return base.replace("</svg>", "".join(parts) + "</svg>")
