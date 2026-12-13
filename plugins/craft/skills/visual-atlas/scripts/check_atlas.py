#!/usr/bin/env python3
"""成品 HTML 的版式自检：画布、字号、省略号、外链、内容占比、连线穿框、标签重叠。

纯标准库、不需要浏览器：解析内联 SVG 的坐标自己算。审稿发现的四类盲区
（穿框 / 互压 / 占比 / 字号）都在这里变成可执行断言，退出码非 0 即不通过。

用法：
    python3 check_atlas.py <产物.html>

检查项与判据（与 references/style-guide.md 一致）：
- 每个 SVG 的 viewBox 宽必须 1180
- 字号只允许 24 / 15 / 14 / 12.5 / 12
- <text> 内容里不能出现省略号
- 不得引用外部资源
- 内容横向占比 ≥ 60%（画布 1180 时即 ≥ 708）
- 连线采样点不得落在其它节点矩形内部（留 4px 边距）
- 同高度文本包围盒不得相交超过 4px
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from svg import text_width  # noqa: E402  复用同一套字宽估算

ALLOWED_SIZES = {12.0, 12.5, 14.0, 15.0, 24.0}
CANVAS_WIDTH = 1180
MIN_CONTENT_RATIO = 0.60


def _num(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_svg(svg):
    vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg)
    width = _num(vb.group(1)) if vb else 0
    height = _num(vb.group(2)) if vb else 0

    rects = []
    for m in re.finditer(r'<rect([^>]*)>', svg):
        attrs = dict(re.findall(r'([a-z-]+)="([^"]*)"', m.group(1)))
        w, h = _num(attrs.get("width")), _num(attrs.get("height"))
        if w <= 2 or h <= 2 or w >= width - 1:
            continue  # 背景板与 marker
        if w > 320 or h > 220:
            continue  # 分组容器：连线本来就该穿过它，不算障碍
        rects.append((_num(attrs.get("x")), _num(attrs.get("y")), w, h))

    texts = []
    for m in re.finditer(r'<text([^>]*)>(.*?)</text>', svg, re.S):
        attrs = dict(re.findall(r'([a-z-]+)="([^"]*)"', m.group(1)))
        content = re.sub(r'<[^>]+>', '', m.group(2)).strip()
        if not content:
            continue
        size = _num(attrs.get("font-size"), 12)
        x, y = _num(attrs.get("x")), _num(attrs.get("y"))
        anchor = attrs.get("text-anchor", "middle")
        tw = text_width(content, size)
        if anchor == "middle":
            x0 = x - tw / 2
        elif anchor == "end":
            x0 = x - tw
        else:
            x0 = x
        texts.append((x0, y - size, tw, size * 1.2, content, size))

    def inside_rect(points):
        """两端都落在同一个节点内的是卡内分隔线，不是连线。"""
        if len(points) < 2:
            return False
        (x1, y1), (x2, y2) = points[0], points[-1]
        for rx, ry, rw, rh in rects:
            if rx <= x1 <= rx + rw and rx <= x2 <= rx + rw and ry <= y1 <= ry + rh and ry <= y2 <= ry + rh:
                return True
        return False

    polylines = []
    for m in re.finditer(r'<(?:polyline|line)([^>]*)>', svg):
        attrs = dict(re.findall(r'([a-z0-9-]+)="([^"]*)"', m.group(1)))
        if m.group(0).startswith("<line"):
            x1, y1 = _num(attrs.get("x1")), _num(attrs.get("y1"))
            x2, y2 = _num(attrs.get("x2")), _num(attrs.get("y2"))
            if abs(x2 - x1) < 0.5 and abs(y2 - y1) < 0.5:
                continue
            polylines.append([(x1, y1), (x2, y2)])
        else:
            pts = [(float(a), float(b)) for a, b in re.findall(r"([\d.]+),([\d.]+)", attrs.get("points", ""))]
            if len(pts) >= 2:
                polylines.append(pts)
    polylines = [p for p in polylines if not inside_rect(p)]
    return width, height, rects, texts, polylines


def crossings(polylines, rects):
    hits = 0
    for pts in polylines:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            for rx, ry, rw, rh in rects:
                for t in (0.1, 0.3, 0.5, 0.7, 0.9):
                    x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
                    if rx + 4 < x < rx + rw - 4 and ry + 4 < y < ry + rh - 4:
                        hits += 1
                        break
                else:
                    continue
                break
    return hits


def overlaps(texts):
    hits = 0
    for i, a in enumerate(texts):
        ax, ay, aw, ah = a[:4]
        for b in texts[i + 1:]:
            bx, by, bw, bh = b[:4]
            ox = min(ax + aw, bx + bw) - max(ax, bx)
            oy = min(ay + ah, by + bh) - max(ay, by)
            if ox > 4 and oy > 4:
                hits += 1
    return hits


def main(path):
    html = Path(path).expanduser().read_text()
    problems = []
    svgs = re.findall(r'<svg.*?</svg>', html, re.S)
    print(f"文件 {path}：{len(svgs)} 张图")

    if re.search(r'(?:src|href)\s*=\s*"(?:https?:)?//(?!www\.w3\.org)', html):
        problems.append("存在外部资源引用")

    for index, svg in enumerate(svgs, 1):
        width, height, rects, texts, polylines = parse_svg(svg)
        title_m = re.search(r'<title[^>]*>(.*?)</title>', svg, re.S)
        title = (title_m.group(1).strip() if title_m else f"图 {index}")[:20]

        bad_sizes = sorted({t[5] for t in texts if t[5] not in ALLOWED_SIZES})
        ell = sum(1 for t in texts if "…" in t[4])
        cross = crossings(polylines, rects)
        lap = overlaps(texts)
        xs = [r[0] for r in rects] + [t[0] for t in texts]
        xe = [r[0] + r[2] for r in rects] + [t[0] + t[2] for t in texts]
        span = (max(xe) - min(xs)) if xs and xe else 0
        ratio = span / width if width else 0

        flags = []
        if width != CANVAS_WIDTH:
            flags.append(f"viewBox 宽 {width:.0f}")
        if bad_sizes:
            flags.append(f"字号 {bad_sizes}")
        if ell:
            flags.append(f"省略号 {ell}")
        if cross:
            flags.append(f"穿框 {cross}")
        if lap:
            flags.append(f"标签重叠 {lap}")
        if ratio < MIN_CONTENT_RATIO:
            flags.append(f"内容占比 {ratio:.0%}")
        print(f"  {'✗' if flags else '✓'} {title:<22} 占比 {ratio:>4.0%}  " + ("；".join(flags) or "ok"))
        if flags:
            problems.append(f"{title}: {'；'.join(flags)}")

    print()
    if problems:
        print("不通过：")
        for p in problems:
            print(" -", p)
        return 1
    print("全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "atlas.html"))
