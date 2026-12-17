"""Offline atlas CLI. Cache only verified local inputs, never executable model output."""

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import webbrowser
from functools import lru_cache
from pathlib import Path

from jsonschema import ValidationError

import geometry
from browser import inspect
from build_atlas import build_atlas
from check_atlas import main as check
from engine import FONTS, HERE, render


@lru_cache(1)
def version():
    h = hashlib.sha256()
    for p in sorted(
        [
            *HERE.glob("*.py"),
            *(HERE/"templates").glob("*.py"),
            *(HERE.parent/"themes").glob("*.json"),
            *HERE.glob("*.json"),
            *HERE.glob("*.cjs"),
            HERE.parent / "assets/atlas.css",
            HERE.parent / "node_modules/elkjs/lib/elk.bundled.js",
            *map(Path, FONTS),
        ]
    ):
        h.update(p.read_bytes())
    return h.hexdigest()


def compile_one(d, theme, cache=None):
    key = hashlib.sha256(
        (version() + theme + json.dumps(d, sort_keys=True, ensure_ascii=False)).encode()
    ).hexdigest()
    f = cache / (key + ".svg") if cache else None
    if f and f.exists():
        return f.read_text(), True
    s = render(d, theme)
    r, l, issues = geometry.shapes(s)
    if issues or geometry.collisions(l, r):
        raise ValueError("E203 复核路径与节点相交")
    if f:
        cache.mkdir(exist_ok=True, parents=True)
        with tempfile.NamedTemporaryFile("w", dir=cache, delete=False) as tmp:
            tmp.write(s)
        os.replace(tmp.name, f)
    return s, False


def scope(s, i):
    ids = re.findall(r'\bid="([^"]+)"', s.replace("data-id=", "data-key="))
    for key in sorted(set(ids), key=len, reverse=True):
        for pat in [' id="{}"', 'aria-labelledby="{}"', "url(#{})"]:
            s = s.replace(pat.format(key), pat.format(f"f{i}-{key}"))
    return s


def build(ds, out, theme="classic", cached=True):
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(ds, dict):
        ds = [ds]
    if not ds:
        raise ValueError("没有输入")
    cache = out.parent / ".atlas-cache" if cached else None
    chapters = []
    hits = 0
    figures = []
    for i, d in enumerate(ds):
        s, hit = compile_one(d, theme, cache)
        hits += hit
        s = scope(s, i)
        figures.append(s)
        block = dict(
            kind="figure",
            svg=s,
            caption=f"图 {i+1:02d} · {d['title']}",
            note=d.get("note", ""),
            warn=d.get("warn", ""),
        )
        chapters.append(
            dict(
                id=f"figure-{i+1}",
                title=d["title"],
                summary=d.get("source", ""),
                blocks=[block],
            )
        )
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        tmp = Path(td) / out.name
        build_atlas(
            dict(title=ds[0].get("report", ds[0]["title"]), chapters=chapters), tmp
        )
        if check(tmp):
            raise ValueError("E301 版式检查失败")
        errors = inspect(tmp)
        if any(errors):
            raise ValueError(f"E302 实测文字问题 {errors}")
        dest = out.with_suffix(".figures")
        dest.mkdir(exist_ok=True)
        for i, s in enumerate(figures):
            (dest / f"{i+1:02d}.svg").write_text(s)
        os.replace(tmp, out)
    print(f"{out} · cache {hits}/{len(ds)}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["build", "check", "preview", "bench"])
    p.add_argument("file", type=Path)
    p.add_argument("out", nargs="?")
    p.add_argument(
        "--theme", choices=["classic", "compact", "refined"], default="classic"
    )
    p.add_argument("--no-cache", action="store_true")
    a = p.parse_args()
    if a.action == "build":
        if (
            not a.out
            or Path(a.out).suffix.lower() != ".html"
            or Path(a.out).resolve() == a.file.resolve()
        ):
            p.error("请指定独立 .html 输出")
        build(json.loads(a.file.read_text()), a.out, a.theme, not a.no_cache)
    elif a.action == "check":
        if check(a.file):
            return 1
        results = inspect(a.file, True)
        if any(results):
            print(results)
            return 1
    elif a.action == "preview":
        webbrowser.open(a.file.resolve().as_uri())
    else:
        import statistics
        import time

        d = json.loads(a.file.read_text())
        values = []
        for _ in range(30):
            start = time.perf_counter()
            render(d, a.theme)
            values.append((time.perf_counter() - start) * 1000)
        print({"median_ms": statistics.median(values), "p95_ms": sorted(values)[28]})


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValidationError as ex:
        sys.exit(f"E100 {ex.json_path}: {ex.message}")
    except (ValueError, KeyError) as ex:
        sys.exit(str(ex))
