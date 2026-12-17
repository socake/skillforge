"""把章节 manifest 组装成零外部请求的单文件 HTML。

组装层只做三件事：把图函数产出的 SVG 原样内联、把受信文本块原样插入、
把其余用户内容全部转义。这样「不改原文」与「不引外链」两条约束
可以在一个位置审计，而不是散落在模板里。
"""

from __future__ import annotations

import html as _html
from styles import stylesheet
import json
import re
import sys
from pathlib import Path

_CSS_PATH = Path(__file__).resolve().parent.parent / "assets" / "atlas.css"

_JS = r"""
(function () {
  "use strict";
  var root = document.documentElement;
  var search = document.getElementById("atlas-search");
  var status = document.getElementById("search-status");
  var chapters = Array.prototype.slice.call(document.querySelectorAll(".chapter"));
  var links = Array.prototype.slice.call(document.querySelectorAll(".toc a[data-target]"));
  var empty = document.getElementById("empty-state");

  function filter() {
    var query = (search && search.value ? search.value : "").trim().toLowerCase();
    var shown = 0;
    chapters.forEach(function (chapter) {
      var haystack = (chapter.getAttribute("data-search") || "").toLowerCase();
      var hit = !query || haystack.indexOf(query) !== -1;
      chapter.hidden = !hit;
      if (hit) shown += 1;
      links.forEach(function (link) {
        if (link.getAttribute("data-target") === chapter.id) link.hidden = !hit;
      });
    });
    if (status) status.textContent = query ? shown + " / " + chapters.length + " 章" : "";
    if (empty) empty.hidden = shown !== 0;
  }

  if (search) {
    search.addEventListener("input", filter);
    search.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        search.value = "";
        filter();
        search.blur();
      }
    });
  }

  document.addEventListener("keydown", function (event) {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      if (search) { search.focus(); search.select(); }
    }
  });

  var themeButton = document.getElementById("theme-toggle");
  var THEME_KEY = "visual-atlas-theme";
  function applyTheme(theme) {
    root.setAttribute("data-theme", theme);
    if (themeButton) themeButton.textContent = theme === "dark" ? "浅色" : "深色";
  }
  var saved = null;
  try { saved = localStorage.getItem(THEME_KEY); } catch (error) { saved = null; }
  var prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  applyTheme(saved || (prefersDark ? "dark" : "light"));
  if (themeButton) {
    themeButton.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(next);
      try { localStorage.setItem(THEME_KEY, next); } catch (error) { /* 隐私模式下静默 */ }
    });
  }

  var printButton = document.getElementById("print-button");
  if (printButton) {
    printButton.addEventListener("click", function () { window.print(); });
  }

  if ("IntersectionObserver" in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        links.forEach(function (link) {
          link.classList.toggle("active", link.getAttribute("data-target") === entry.target.id);
        });
      });
    }, { rootMargin: "-20% 0px -70% 0px" });
    chapters.forEach(function (chapter) { observer.observe(chapter); });
  }
})();
"""

_TAG = re.compile(r"<[^>]+>")



_ZOOM_JS = r"""(function () {
  var box = document.createElement("div");
  box.className = "lightbox";
  box.hidden = true;
  box.innerHTML = '<button type="button" class="lightbox-close" aria-label="关闭">关闭</button><div class="lightbox-body"></div>';
  document.body.appendChild(box);
  var body = box.querySelector(".lightbox-body");
  function close() { box.hidden = true; body.innerHTML = ""; }
  document.addEventListener("click", function (event) {
    var zoom = event.target.closest("[data-zoom]");
    if (zoom) {
      var figure = zoom.closest("figure");
      var svg = figure.querySelector(".figure-scroll svg");
      if (!svg) return;
      body.innerHTML = "";
      body.appendChild(svg.cloneNode(true));
      box.hidden = false;
      return;
    }
    if (event.target === box || event.target.closest(".lightbox-close")) close();
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !box.hidden) close();
  });
})();"""

def _esc(value) -> str:
    return _html.escape("" if value is None else str(value), quote=True)


def _plain(value) -> str:
    return re.sub(r"\s+", " ", _html.unescape(_TAG.sub(" ", str(value)))).strip()


def _svg_text(markup) -> str:
    """把图内文字纳入搜索索引；只取 <text> 内容，不把标签名带进索引。"""
    parts = re.findall(r"<text[^>]*>(.*?)</text>", str(markup), re.S)
    return " ".join(_plain(part) for part in parts)


def _chapter_id(chapter: dict, index: int) -> str:
    raw = str(chapter.get("id") or "").strip()
    return raw or f"chapter-{index + 1}"


def _search_text(chapter: dict) -> str:
    chunks = [str(chapter.get("title", "")), str(chapter.get("summary", ""))]
    for block in chapter.get("blocks", []):
        kind = block.get("kind")
        if kind == "figure":
            chunks.extend(
                str(block.get(key, ""))
                for key in ("caption", "note", "warn")
            )
            chunks.append(_svg_text(block.get("svg", "")))
        elif kind == "text":
            chunks.append(_plain(block.get("html", "")))
        elif kind == "table":
            chunks.extend(str(cell) for cell in block.get("headers", []))
            for row in block.get("rows", []):
                chunks.extend(str(cell) for cell in row)
    return " ".join(part for part in chunks if part)


def _render_table(block: dict) -> str:
    headers = [str(cell) for cell in block.get("headers", [])]
    rows = block.get("rows", [])
    head = "".join(f"<th>{_esc(cell)}</th>" for cell in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{_esc(cell)}</td>" for cell in row) + "</tr>"
        for row in rows
    )
    return (
        '<div class="table-wrap"><table><thead><tr>'
        f"{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def _render_figure(block: dict, number: int) -> str:
    caption = str(block.get("caption", ""))
    note = str(block.get("note", "")).strip()
    warn = str(block.get("warn", "")).strip()
    annotations = []
    if note:
        annotations.append(
            f'<div class="note"><b>看什么</b><p>{_esc(note)}</p></div>'
        )
    if warn:
        annotations.append(
            f'<div class="warn"><b>最容易画错</b><p>{_esc(warn)}</p></div>'
        )
    annotation_html = (
        f'<div class="annotations">{"".join(annotations)}</div>' if annotations else ""
    )
    # caption 里已经带「图 N · …」时不再前置编号，否则页面上会出现「图 1 图 1 · …」。
    stripped = re.sub(r'^\s*图\s*\d+\s*[·.、:：-]?\s*', '', str(caption or ''))
    caption_html = (
        f'<figcaption><span class="toc-num">图 {number}</span> {_esc(stripped)}</figcaption>'
        if stripped
        else f'<figcaption><span class="toc-num">图 {number}</span></figcaption>'
    )
    return (
        f'<figure class="figure" data-figure="{number}">'
        f'<div class="figure-scroll">{block.get("svg", "")}</div>'
        f"{caption_html}"
        '<button type="button" class="figure-zoom" data-zoom>放大</button>'
        '<p class="figure-hint">图可横向滑动查看</p>'
        f"{annotation_html}</figure>"
    )


def _render_blocks(blocks: list, figure_counter: int):
    parts = []
    for block in blocks or []:
        kind = block.get("kind")
        if kind == "figure":
            figure_counter += 1
            parts.append(_render_figure(block, figure_counter))
        elif kind == "text":
            # text.html 是受信内容（由抽取步骤生成），保留原始标签以支持段落/列表。
            parts.append(f'<div class="prose">{block.get("html", "")}</div>')
        elif kind == "table":
            parts.append(_render_table(block))
        else:
            raise ValueError(f"未知 block.kind: {kind!r}")
    return "".join(parts), figure_counter


def _render_chapter(chapter: dict, index: int, figure_counter: int):
    chapter_id = _chapter_id(chapter, index)
    blocks_html, figure_counter = _render_blocks(
        chapter.get("blocks", []), figure_counter
    )
    search_text = _search_text(chapter).lower()
    rendered = (
        f'<section class="chapter" id="{_esc(chapter_id)}" '
        f'data-search="{_esc(search_text)}">'
        f'<div class="chapter-head"><span class="chapter-num">{index + 1:02d}</span>'
        f'<h2>{_esc(chapter.get("title", ""))}</h2></div>'
        f'<p class="summary">{_esc(chapter.get("summary", ""))}</p>'
        f"{blocks_html}</section>"
    )
    return rendered, figure_counter


def _render_toc(chapters: list) -> str:
    links = []
    for index, chapter in enumerate(chapters):
        chapter_id = _chapter_id(chapter, index)
        links.append(
            f'<a href="#{_esc(chapter_id)}" data-target="{_esc(chapter_id)}">'
            f'<span class="toc-num">{index + 1:02d}</span>'
            f'<span>{_esc(chapter.get("title", ""))}</span></a>'
        )
    return "".join(links)


def _validate(manifest: dict) -> None:
    seen = set()
    for index, chapter in enumerate(manifest.get("chapters", [])):
        cid = chapter.get("id") or f"chapter-{index}"
        if cid in seen:
            raise ValueError(f"chapter id 重复：{cid}")
        seen.add(cid)
        for block in chapter.get("blocks", []):
            if block.get("kind") == "figure" and not str(block.get("svg", "")).strip():
                raise ValueError(f"chapter {cid} 有 figure 但没有 svg 内容")


def build_atlas(manifest: dict, out_path: str) -> str:
    """把 manifest 写成单文件 HTML，返回同一份字符串。"""
    if not isinstance(manifest, dict):
        raise TypeError("manifest 必须是 dict")
    chapters = list(manifest.get("chapters", []))
    title = str(manifest.get("title") or "Visual Atlas")
    css = stylesheet(_CSS_PATH.read_text(encoding="utf-8"))

    chapter_parts = []
    figure_counter = 0
    for index, chapter in enumerate(chapters):
        rendered, figure_counter = _render_chapter(chapter, index, figure_counter)
        chapter_parts.append(rendered)

    hero = (
        '<section class="hero">'
        '<p class="eyebrow">VISUAL ATLAS</p>'
        f"<h1>{_esc(title)}</h1>"
        "<p>把长文档压缩成可扫读的图与表；每张图配「看什么」与「最容易画错」。</p>"
        f'<p class="meta">{len(chapters)} 章 · {figure_counter} 图 · 单文件离线版</p>'
        "</section>"
    )

    _validate(manifest)
    document = f"""<!doctype html>
<html lang="zh-CN" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<meta name="color-scheme" content="light dark">
<title>{_esc(title)}</title>
<style>
{css}
</style>
</head>
<body>
<a class="skip-link" href="#main">跳到正文</a>
<header class="topbar">
  <a class="brand" href="#main"><span class="brand-mark">VA</span><span>Visual Atlas</span></a>
  <div class="search">
    <input id="atlas-search" type="search" autocomplete="off"
      placeholder="搜索章节标题与正文…（Ctrl+K）" aria-label="搜索章节">
    <span class="search-status" id="search-status" aria-live="polite"></span>
  </div>
  <div class="topbar-actions">
    <button class="ghost-button" id="theme-toggle" type="button" aria-label="切换明暗主题">深色</button>
    <button class="ghost-button" id="print-button" type="button">打印</button>
  </div>
</header>
<div class="layout">
  <aside class="sidebar">
    <p class="toc-label">目录</p>
    <nav class="toc" aria-label="章节目录">
      {_render_toc(chapters)}
    </nav>
    <p class="sidebar-foot">搜索支持标题、摘要、图注与表格；Ctrl+K 聚焦。</p>
  </aside>
  <main class="main" id="main">
    {hero}
    {''.join(chapter_parts)}
    <p class="empty-state" id="empty-state" hidden>没有匹配的章节。</p>
    <p class="page-foot">visual-atlas · 所有样式与脚本内联，断网可开</p>
  </main>
</div>
<script>{_ZOOM_JS}</script>
<script>
{_JS}
</script>
</body>
</html>
"""

    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document, encoding="utf-8")
    return document


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 2:
        print("用法: python3 build_atlas.py manifest.json out.html", file=sys.stderr)
        return 2
    manifest = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    html = build_atlas(manifest, argv[1])
    print(f"已写入 {argv[1]}（{len(html)} 字符）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
