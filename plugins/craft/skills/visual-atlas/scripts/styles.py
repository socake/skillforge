"""Shared SVG and stylesheet tokens. Keep CSS variable fallbacks in standalone SVG."""

import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "themes"


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text())


TOKENS = read("tokens")
COLORS = TOKENS["colors"]
THEMES = {k: read(k) for k in ("classic", "refined", "compact")}


@lru_cache(maxsize=128)
def expand(text):
    return re.sub(r"@([a-zA-Z0-9_-]+)@", lambda m: COLORS[m[1]], text)


def finish(markup, theme):
    overrides = THEMES.get(theme, THEMES["classic"])["overrides"]
    if not overrides:
        return markup
    return (
        markup.replace(
            f'stroke-width="{TOKENS["stroke"]}"',
            f'stroke-width="{overrides["stroke"]}"',
        )
        .replace(f'rx="{TOKENS["nodeRadius"]}"', f'rx="{overrides["nodeRadius"]}"')
        .replace(COLORS["app-border"], overrides["border"])
    )


def stylesheet(source):
    for key, lines in read("css").items():
        source = source.replace("/* theme:" + key + " */", expand("\n".join(lines)))
    return source
