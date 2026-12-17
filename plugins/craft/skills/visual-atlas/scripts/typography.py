"""Font metrics and semantic node sizing."""

import math
import re
import subprocess
from functools import lru_cache

from PIL import ImageFont

from styles import TOKENS

FONTS = [
    subprocess.check_output(
        ["fc-match", "-f", "%{file}", TOKENS["cjk"] + suffix], text=True
    )
    for suffix in ("", ":style=Bold")
]


@lru_cache(16)
def font(size, bold):
    return ImageFont.truetype(
        FONTS[bold], size=int(size * 2), index=2 if FONTS[bold].endswith("ttc") else 0
    )


@lru_cache(8192)
def width(s, size=12.5, bold=False):
    return math.ceil(font(size, bold).getlength(s) / 2)


def wrap(s, w, size, bold):
    out = []
    for line in s.splitlines():
        part = ""
        for word in re.findall(r"[a-zA-Z0-9_./-]+|.", line):
            for chunk in [word] if width(word, size, bold) <= w else word:
                if width(part + chunk, size, bold) > w:
                    out.append(part)
                    part = ""
                part += chunk
        if part:
            out.append(part)
    return out


def prepare(n, w):
    parts = [(s, 15, 700) for s in wrap(n["label"], w - 20, 15, True)] + [
        (s, 12.5, 400) for s in wrap(n.get("sub", ""), w - 20, 12.5, False)
    ]
    return dict(n, w=w, h=max(66, 22 + 21 * len(parts)), lines=parts)
