"""Offline CI entry. Optional paired timing and pixel checks on two installations."""

import argparse
import json
import math
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def measure(skill, out, mode):
    cmd = [sys.executable, str(ROOT / "replay.py"), str(skill), str(out), mode]
    start = time.monotonic()
    r = subprocess.run(
        cmd,
        check=True,
        capture_output=True,
        text=True,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=""),
    )
    if mode == "time":
        return json.loads(r.stdout)
    return (time.monotonic() - start) * 1000


def stats(a):
    return [
        round(statistics.median(a), 3),
        round(sorted(a)[math.ceil(len(a) * 0.95) - 1], 3),
    ]


def timings(pair, out):
    raw = {name: {"cold": [], "full": [], "warm": [], "edit": []} for name, _ in pair}
    for i in range(6):
        for name, skill in pair if i % 2 == 0 else pair[::-1]:
            data = raw[name]
            data["cold"].append(measure(skill, out / name, "cold"))
            for k, a in measure(skill, out / name, "time").items():
                data[k].extend(a)
    (out / "raw.json").write_text(json.dumps(raw, indent=2))
    return {name: {k: stats(a) for k, a in data.items()} for name, data in raw.items()}


def pixels(pair, out):

    from PIL import Image, ImageChops
    from playwright.sync_api import sync_playwright

    diffs = {}
    with sync_playwright() as pw:
        local = sorted(
            (Path.home() / ".cache/ms-playwright").glob(
                "chromium-*/chrome-linux*/chrome"
            )
        )
        b = pw.chromium.launch(
            args=[
                "--disable-gpu",
                "--disable-partial-raster",
                "--num-raster-threads=1",
            ],
            **({"executable_path": str(local[-1])} if local else {}),
        )
        for theme in ["classic", "compact", "refined"]:
            for width in (1520, 390):
                for name, _ in pair:
                    page = b.new_page(
                        offline=True,
                        viewport={"width": width, "height": 900},
                        reduced_motion="reduce",
                    )
                    page.goto((out / name / (theme + ".html")).as_uri())
                    page.evaluate("document.fonts.ready")
                    page.add_style_tag(
                        content="*{transition:none!important;animation:none!important;caret-color:transparent!important}"
                    )
                    for kind in ("light", "dark"):
                        page.evaluate(
                            "(k)=>document.documentElement.dataset.theme=k", kind
                        )
                        key = f"{theme}-{width}-{kind}.png"
                        page.evaluate(
                            "new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))"
                        )
                        page.screenshot(
                            path=out / name / key, full_page=True, timeout=90000
                        )
                    page.close()
                for kind in ("light", "dark"):
                    key = f"{theme}-{width}-{kind}.png"
                    a, bp = [out / n / key for n, _ in pair]
                    if a.read_bytes() == bp.read_bytes():
                        diffs[key] = 0
                        continue
                    with Image.open(a) as x, Image.open(bp) as y:
                        if x.size != y.size:
                            diffs[key] = "尺寸变化"
                            continue
                        diff = ImageChops.difference(x.convert("RGB"), y.convert("RGB"))
                        red, green, blue = diff.split()
                        mask = ImageChops.lighter(red, ImageChops.lighter(green, blue))
                        diffs[key] = sum(mask.histogram()[1:])
        b.close()
    return diffs


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--baseline", type=Path)
    p.add_argument("--candidate", type=Path, default=ROOT.parent)
    p.add_argument("--timing", action="store_true")
    p.add_argument("--pixels", action="store_true")
    a = p.parse_args()
    if a.pixels and not a.baseline:
        p.error("--pixels requires --baseline")
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    pair = [("candidate", a.candidate.resolve())]
    if a.baseline:
        pair.insert(0, ("baseline", a.baseline.resolve()))
    result = {}
    gold = json.loads((ROOT / "golden.json").read_text())
    for name, skill in pair:
        target = out / name
        if (target / "hashes.json").exists():
            raise SystemExit("Choose a clean output directory")
        measure(skill, target, "render")
        hashes = json.loads((target / "hashes.json").read_text())
        changed = sorted(
            k for k in hashes.keys() | gold.keys() if hashes.get(k) != gold.get(k)
        )
        result[name] = {
            "differences": changed,
            "svg": sum(k.endswith(".svg") for k in hashes),
        }
    if a.timing:
        result["timing_ms"] = timings(pair, out)
    if a.pixels:
        result["pixels"] = pixels(pair, out)
    (out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps(result, ensure_ascii=False))
    return int(
        any(result[n]["differences"] for n, _ in pair)
        or any(result.get("pixels", {}).values())
    )


if __name__ == "__main__":
    sys.exit(main())
