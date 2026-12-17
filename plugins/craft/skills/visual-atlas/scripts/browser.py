"""Measure final rendered text and exercise the actual offline controls."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

CHECK = """() => Array.from(document.querySelectorAll('.figure-scroll svg'),svg=>{
 const v=svg.viewBox.baseVal, issues=[], boxes=[], nodes=[...svg.querySelectorAll('rect')].filter(r=>(r.closest('[data-role=node]')&&r.width.baseVal.value>4)||(!r.closest('[data-role]')&&r.width.baseVal.value<v.width-1&&r.height.baseVal.value>=24&&!r.getAttribute('stroke-dasharray')&&r.getAttribute('rx')!='12')).map(r=>r.getBBox())
 const meet=(a,b,m)=>Math.min(a.x+a.width,b.x+b.width)-Math.max(a.x,b.x)>m && Math.min(a.y+a.height,b.y+b.height)-Math.max(a.y,b.y)>m
 for(const t of svg.querySelectorAll('text')){
  const a=t.getBBox(),s=t.textContent
  if(a.x<-.1||a.y<-.1||a.x+a.width>v.width+.1||a.y+a.height>v.height+.1||s.trim().endsWith('…'))issues.push(['overflow',s])
  for(const [b,n] of boxes)if(meet(a,b,1))issues.push(['overlap',s,n])
  boxes.push([a,s])
  const parent=t.closest('[data-role=node]')?.querySelector('rect')?.getBBox()
  for(const b of (parent?[parent]:nodes))if(parent||meet(a,b,1)){
    if(a.x<b.x-.1||a.y<b.y-.1||a.x+a.width>b.x+b.width+.1||a.y+a.height>b.y+b.height+.1)issues.push(['outside node',s])
  }
 }
 return issues
})"""


def inspect(file, exercise=False, shot=None):
    with sync_playwright() as pw:
        opts = {}
        local = list(
            (Path.home() / ".cache/ms-playwright").glob(
                "chromium-*/chrome-linux*/chrome"
            )
        )
        if local:
            opts["executable_path"] = str(sorted(local)[-1])
        b = pw.chromium.launch(**opts)
        page = b.new_page(offline=True, viewport={"width": 1540, "height": 960})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(Path(file).resolve().as_uri())
        page.evaluate("document.fonts.ready")
        results = page.evaluate(CHECK)
        if shot:
            page.screenshot(path=shot, full_page=True)
        if exercise:
            assert results and page.locator(".toc a").count()
            for a in page.locator(".toc a").all():
                a.click()
                assert page.url.endswith(a.get_attribute("href"))
            page.keyboard.press("Control+k")
            assert page.evaluate("document.activeElement.id==='atlas-search'")
            page.fill("#atlas-search", "___absent___")
            assert not page.locator(".chapter:visible").count()
            page.fill("#atlas-search", "")
            page.locator(".figure-zoom").first.click()
            assert page.locator(".lightbox-body svg").is_visible()
            page.keyboard.press("Escape")
            page.click("#theme-toggle")
            page.reload()
            assert page.locator("html").get_attribute("data-theme") == "dark"
            assert page.evaluate(CHECK) == results
            page.emulate_media(media="print")
            assert (
                page.locator(".chapter:visible").count()
                == page.locator(".toc a").count()
            )
            assert len(page.pdf(format="A4")) > 1000
            page.emulate_media(media="screen")
            page.set_viewport_size({"width": 390, "height": 800})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        b.close()
        if errors:
            raise RuntimeError(errors)
        return results


if __name__ == "__main__":
    r = inspect(sys.argv[1], True)
    print(json.dumps(r, ensure_ascii=False))
    sys.exit(int(any(r)))
