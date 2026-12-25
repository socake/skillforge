#!/usr/bin/env python3
import argparse
import base64
import difflib
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops
from playwright.sync_api import expect, sync_playwright

os.umask(0o077)
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.getenv("BV_OUT", Path.home() / "browser-verify-output/v2")).resolve()
STATE = Path(os.getenv("BV_STATE", Path.home() / ".local/share/browser-verify"))
for d in (STATE, OUT, STATE / "cases"):
    d.mkdir(exist_ok=True, parents=True, mode=0o700)
    if d != OUT and (d.stat().st_mode & 0o077 or d.stat().st_uid != os.getuid()):
        raise PermissionError("Use a private directory for BV_STATE")
DEFAULT_CDP = "http://127.0.0.1:9222"


def name(s):
    if not re.fullmatch("[a-zA-Z0-9_-]{1,42}", s):
        raise ValueError("invalid name")
    return s


def dump(p, v):
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2))


def read(p):
    return json.loads(Path(p).read_text())


def connect(p, mode):
    if mode != "local":
        try:
            return p.chromium.connect_over_cdp(
                os.getenv("CDP", DEFAULT_CDP), timeout=8000
            ), "cdp"
        except Exception:
            if mode != "auto":
                raise
    return p.chromium.launch(), "local" if mode == "local" else "local-fallback"


INIT = """()=>{
window.__bv={lcp:null,cls:null,longTasks:null};
for(const [type,key] of [['largest-contentful-paint','lcp'],['layout-shift','cls'],['longtask','longTasks']]){
 if(!PerformanceObserver.supportedEntryTypes.includes(type))continue;
 if(key!='lcp')window.__bv[key]=0;
 new PerformanceObserver(l=>l.getEntries().forEach(e=>{
 if(key=='lcp')window.__bv.lcp=Math.round(e.startTime);
 else if(!e.hadRecentInput)window.__bv[key]+=key=='cls'?e.value:1
 })).observe({type,buffered:true})
}
}"""
AUDIT = """()=>{
let hits=[],seen=[],vw=innerWidth;
function add(el,kind){if(hits.length>=40)return;let r=el.getBoundingClientRect();
hits.push({kind,tag:el.localName,x:Math.round(r.x+scrollX),y:Math.round(r.y+scrollY),w:Math.round(r.width),h:Math.round(r.height)})}
if(document.documentElement.scrollWidth>vw+1)add(document.documentElement,'horizontal-scroll');
for(let el of document.querySelectorAll('button,a,input,select,th,td,label,h1,h2,p,span,[role=button]')){
 let r=el.getBoundingClientRect(),s=getComputedStyle(el);
 if(!r.width||!r.height||s.visibility=='hidden'||s.opacity=='0')continue;
 if(r.right>vw+1||r.left< -1)add(el,'overflow');
 if(el.clientWidth&&el.scrollWidth>el.clientWidth+1&&['hidden','clip'].includes(s.overflowX))add(el,'clipped');
 if(!el.matches('button,input,select,[role=button]'))continue;
 let x=r.x+r.width/2,y=r.y+r.height/2;
 if(x>=0&&x<vw&&y>=0&&y<innerHeight&&!el.contains(document.elementFromPoint(x,y)))add(el,'covered');
 if(seen.some(a=>Math.min(a.right,r.right)-Math.max(a.x,r.x)>2&&Math.min(a.bottom,r.bottom)-Math.max(a.y,r.y)>2))add(el,'overlap');
 if(seen.length<500)seen.push(r)
}
return hits
}"""


def safe_path(url):
    return re.sub(
        r"[^/]{20,}|(?<=/)[0-9]+(?=/|$)", "*", urllib.parse.urlsplit(url).path
    )[:150]


def valid(url):
    u = urllib.parse.urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname or u.username is not None:
        raise ValueError("HTTP(S) URL required")


def recordable(cfg):
    if (
        urllib.parse.urlsplit(cfg["url"]).query
        or "#" in cfg["url"]
        or any("fill" in s for s in cfg.get("steps", []))
    ):
        raise ValueError("cannot record query, fragment or fill")


def shot(page, path, masks):
    page.screenshot(
        path=str(path),
        animations="disabled",
        mask=[
            page.locator(x)
            for x in [
                "input[type=password]",
                "input[autocomplete=one-time-code]",
                *masks,
            ]
        ],
        timeout=12000,
    )


def report(folder, r):
    esc = html.escape

    def img(p):
        return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()

    marks = "".join(
        f'<i title="{a["kind"]}" style="left:{100 * a["x"] / r["width"]}%;top:{100 * a["y"] / r["height"]}%;width:{100 * a["w"] / r["width"]}%;height:{100 * a["h"] / r["height"]}%"></i>'
        for a in r["visual"]
    )
    end = max([1] + [n["start"] + (n["ms"] or 0) for n in r["network"]])
    bars = "".join(
        f'<tr><td>{esc(n["path"])}<td>{n["status"]}<td>{n["ms"]} ms<td style="width:45%"><div style="background:#4589db;height:9px;margin-left:{100 * n["start"] / end}%;width:{max(0.4, 100 * (n["ms"] or 0) / end)}%"></div>'
        for n in r["network"]
    )
    pictures = "".join(
        f'<details><summary>{p.stem}</summary><img src="{img(p)}"></details>'
        for p in sorted(folder.glob("step*.png"))
    )
    (folder / "index.html").write_text(
        f"""<!doctype html><meta charset=utf-8><title>Browser Verify</title><style>body{{max-width:1200px;margin:3em auto;background:#f5f7fa;color:#172c46;font:16px system-ui}}img,table{{width:100%}}pre,table,details{{background:white;padding:12px;overflow:auto}}i{{position:absolute;outline:2px solid #ea512b}}td{{word-break:break-all}}</style><h1>{r["status"]} · {esc(r["case"])}</h1><pre>{esc(json.dumps({k: v for k, v in r.items() if k not in ("network", "dom")}, ensure_ascii=False, indent=2))}</pre><h2>Viewport and possible layout issues</h2><div style="position:relative;overflow:hidden"><img style="display:block" src="{img(folder / "screen.png")}">{marks}</div>{pictures}<h2>Network waterfall</h2><table>{bars}</table>"""
    )


def run(browser, engine, cfg, auth=None, receipts=None):
    """Use one isolated context per case and write evidence even on assertion failure."""
    url = cfg["url"]
    valid(url)
    width, height = cfg.get("size", [1920, 1080])
    scale = cfg.get("scale", 2)
    if width * height * scale**2 > 40_000_000:
        raise ValueError("Viewport too large")
    folder = OUT / (time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8])
    folder.mkdir()
    errors = []
    net = []
    responses = []
    checks = []
    r = dict(
        case=name(cfg.get("name", "adhoc")),
        engine=engine,
        version=browser.version,
        width=width,
        height=height,
        scale=scale,
        theme=cfg.get("theme", "light"),
        network=net,
        errors=errors,
        checks=checks,
        started=time.time(),
        visual=[],
        metrics={},
    )
    ctx = browser.new_context(
        storage_state=auth,
        viewport=dict(width=width, height=height),
        device_scale_factor=scale,
        color_scheme=r["theme"],
        service_workers="block",
    )
    try:
        ctx.route_web_socket("**/*", lambda ws: ws.close())
        page = ctx.new_page()
        page.set_default_timeout(cfg.get("timeout", 8000))
        page.add_init_script("(" + INIT + ")()")
        pending = {}

        def request(q):
            n = dict(
                method=q.method,
                path=safe_path(q.url),
                start=round((time.time() - r["started"]) * 1000),
                status=None,
                ms=None,
            )
            pending[q] = n
            net.append(n)

        def response(a):
            if a.request in pending:
                pending[a.request]["status"] = a.status
                if cfg.get("trace_ids") and a.request.resource_type in (
                    "fetch",
                    "xhr",
                    "document",
                ):
                    ids = {}
                    for key in ("x-request-id", "x-correlation-id", "traceparent"):
                        value = a.headers.get(key, "")
                        if re.fullmatch(r"[A-Za-z0-9_-]{6,96}", value):
                            ids[key] = value
                    if ids:
                        pending[a.request]["ids"] = ids
            if a.status >= 400:
                errors.append("HTTP " + str(a.status) + " " + safe_path(a.url))
            if a.request.resource_type in ("fetch", "xhr"):
                responses.append(a)

        def done(q):
            if q in pending:
                n = pending[q]
                t = q.timing
                n["ms"] = round(t["responseEnd"]) if t["responseEnd"] >= 0 else None
                n["ttfb"] = (
                    round(t["responseStart"]) if t["responseStart"] >= 0 else None
                )

        page.on("request", request)
        page.on("response", response)
        page.on("requestfinished", done)
        page.on(
            "requestfailed",
            lambda q: errors.append("requestfailed " + safe_path(q.url)),
        )
        page.on(
            "console",
            lambda m: errors.append("console.error") if m.type == "error" else None,
        )
        page.on("pageerror", lambda e: errors.append("pageerror"))

        def route(rt):
            q = rt.request
            if q.method not in ("GET", "HEAD", "OPTIONS"):
                errors.append("blocked " + q.method)
                return rt.abort()
            if cfg.get("fixture"):
                if urllib.parse.urlsplit(q.url).netloc != "bv.invalid":
                    return rt.abort()
                if q.url.endswith("/api/jobs"):
                    return rt.fulfill(json={"count": 128})
                return rt.fulfill(
                    content_type="text/html",
                    body=(ROOT / "cases/demo.html").read_text(),
                )
            rt.continue_()

        ctx.route("**/*", route)
        masks = cfg.get("mask", [])
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=20000)
            if cfg.get("ready"):
                page.locator(cfg["ready"]).first.wait_for(state="visible")
                r["metrics"]["readyMs"] = round(page.evaluate("performance.now()"))
            for i, s in enumerate(cfg.get("steps", [])):
                action = next(iter(s))
                loc = page.locator(s[action])
                if action == "click":
                    loc.click()
                elif action == "fill":
                    loc.fill(s["value"])
                elif action == "visible":
                    expect(loc).to_be_visible(timeout=5000)
                elif action == "text":
                    expect(loc).to_have_text(str(s["value"]), timeout=5000)
                elif action == "api":
                    a = next(
                        (
                            a
                            for a in reversed(responses)
                            if urllib.parse.urlsplit(a.url).path == s["path"]
                            and urllib.parse.urlsplit(a.url)[:2]
                            == urllib.parse.urlsplit(page.url)[:2]
                        ),
                        None,
                    )
                    if not a:
                        raise LookupError()
                    v = a.json()
                    for k in s["field"].split("."):
                        v = v[int(k)] if isinstance(v, list) else v[k]
                    expect(loc).to_have_text(str(v), timeout=4000)
                else:
                    raise ValueError()
                checks.append(action)
                shot(page, folder / f"step-{i:02}.png", masks)
            page.wait_for_timeout(cfg.get("settle", 400))
            # Sample hit targets after finite entrance animations, even when the
            # button underneath is already "visible" to Playwright.
            page.evaluate("""async () => {
              const motions = document.getAnimations().filter(a =>
                a.playState === 'running' && Number.isFinite(a.effect?.getComputedTiming().endTime));
              await Promise.race([
                Promise.allSettled(motions.map(a => a.finished)),
                new Promise(resolve => setTimeout(resolve, 1500))
              ]);
            }""")
            if page.locator("input[type=password]:visible").count() or re.search(
                "/(login|sign-in)(/|$)", urllib.parse.urlsplit(page.url).path
            ):
                errors.append("login-required")
            if not page.evaluate(
                "!!(document.body.innerText.trim()||document.querySelector('img,canvas,svg,video,input'))"
            ):
                errors.append("blank")
            r["visual"] = page.evaluate(AUDIT)
            if cfg.get("strict") and r["visual"]:
                errors.append("layout")
            r["metrics"].update(
                page.evaluate(
                    """()=>{let t=performance.getEntriesByType('navigation')[0];return {...window.__bv,dcl:Math.round(t.domContentLoadedEventEnd),load:t.loadEventEnd?Math.round(t.loadEventEnd):null,fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime??null}}"""
                )
            )
            r["dom"] = page.evaluate(
                "()=>Array.from(document.querySelectorAll('*'),e=>e.localName+':'+e.childElementCount).slice(0,10000)"
            )
        except Exception as e:
            errors.append(f"step {len(checks) + 1}: " + type(e).__name__)
        shot(page, folder / "screen.png", masks)
        r["pixels"] = list(Image.open(folder / "screen.png").size)
        r["ended"] = time.time()
        r["utcWindow"] = [
            datetime.fromtimestamp(r[k], timezone.utc).isoformat()
            for k in ("started", "ended")
        ]
        counts = Counter(n["path"] for n in net)
        r["repeatedPaths"] = sorted(k for k, v in counts.items() if v > 1)
        r["slowest"] = sorted(
            [n for n in net if n["ms"] is not None], key=lambda x: x["ms"], reverse=True
        )[:5]
        dump(
            folder / "trace.json",
            {
                "traceEvents": [
                    dict(
                        name=n["path"],
                        cat="network",
                        ph="X",
                        ts=n["start"] * 1000,
                        dur=n["ms"] * 1000,
                        pid=1,
                        tid=i,
                    )
                    for i, n in enumerate(net)
                    if n["ms"] is not None
                ]
            },
        )
        r["status"] = "FAIL" if errors else "PASS"
        if cfg.get("har"):
            dest = Path(cfg["har"]).expanduser()
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("x") as f:
                json.dump(
                    dict(
                        url=safe_path(url),
                        nav_start=r["started"],
                        nav_end=r["ended"],
                        nav_duration_s=r["ended"] - r["started"],
                        events=net,
                    ),
                    f,
                )
        dump(folder / "result.json", r)
        report(folder, r)
        if receipts is not None:
            receipts.append(str(folder / "index.html"))
        print(
            r["status"],
            engine,
            r["pixels"],
            errors[:4],
            "layout",
            len(r["visual"]),
            folder / "index.html",
        )
        return not errors
    finally:
        ctx.close()


def compare(a, b, limit):
    a, b = [Path(x).resolve() for x in (a, b)]
    x, y = [read(p / "result.json") for p in (a, b)]
    if any(x[k] != y[k] for k in ("pixels", "width", "height", "theme")):
        raise ValueError("viewport mismatch")
    left, r = [Image.open(p / "screen.png").convert("RGB") for p in (a, b)]
    d = ImageChops.difference(left, r)
    mask = np.max(np.asarray(d), axis=2) > 12
    pct = 100 * float(mask.mean())
    highlight = left.convert("L").convert("RGB")
    highlight.paste((255, 49, 80), (0, 0, *left.size), Image.fromarray(mask))
    folder = OUT / ("diff-" + uuid.uuid4().hex[:10])
    folder.mkdir()
    highlight.save(folder / "diff.png")
    delta = {
        k: round(v - x["metrics"][k], 3)
        for k, v in y["metrics"].items()
        if v is not None and x["metrics"].get(k) is not None
    }
    summary = dict(
        changedPercent=pct,
        metricsDelta=delta,
        domDiff=list(difflib.unified_diff(x.get("dom", []), y.get("dom", [])))[:200],
    )
    dump(folder / "diff.json", summary)
    for p, f in [(a, "before"), (b, "after")]:
        shutil.copyfile(p / "screen.png", folder / (f + ".png"))
    (folder / "index.html").write_text(
        """<!doctype html><meta charset=utf-8><style>img,input{width:100%}div{position:relative}body{max-width:1200px;margin:auto;font:16px system-ui}</style><h1>Before / After</h1><input type=range oninput="document.querySelector('#after').style.clipPath='inset(0 0 0 '+this.value+'%)'"><div><img src=before.png><img id=after style="position:absolute;left:0;clip-path:inset(0 0 0 50%)" src=after.png></div><img src=diff.png><pre>"""
        + html.escape(json.dumps(summary, indent=2))
        + "</pre>"
    )
    print(f"{pct:.4f}%", folder / "index.html")
    return pct <= limit and x["status"] == y["status"] == "PASS"


def history(case):
    rows = []
    for f in sorted(OUT.glob("*/result.json")):
        r = read(f)
        if r["case"] == case:
            rows.append(
                [
                    f.parent.name,
                    r["engine"],
                    r["width"],
                    r["theme"],
                    r["status"],
                    r["metrics"].get("readyMs"),
                    r["metrics"].get("lcp"),
                    len(r["visual"]),
                ]
            )
    print("run engine width theme status readyMs LCP layout")
    for row in rows[-20:]:
        print(*row)
    if rows:
        peak = max([1] + [v for row in rows for v in row[5:7] if v is not None])
        path = OUT / (name(case) + "-history.html")
        table = ""
        for row in rows[-100:]:
            table += "<tr>" + "".join("<td>" + html.escape(str(v)) for v in row[:5])
            for v in row[5:7]:
                table += "<td>" + (
                    f'<meter min="0" max="{peak}" value="{v}"></meter> {v}'
                    if v is not None
                    else "—"
                )
            table += f"<td>{row[-1]}"
        path.write_text(
            "<meta charset=utf-8><style>body{font:16px system-ui}td,th{padding:8px}tr:nth-child(even){background:#eef5ff}</style><h1>"
            + case
            + "</h1><table><tr><th>Run<th>Engine<th>Width<th>Theme<th>Status<th>Ready ms<th>LCP ms<th>Layout"
            + table
            + "</table>"
        )
        print(path)
    return bool(rows)


def casefile(s):
    p = STATE / "cases" / (name(s) + ".json")
    bundled = ROOT / "cases" / p.name
    return bundled if bundled.is_file() else p


def send(path, args):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(45)
        sock.connect(str(path))
        sock.sendall(json.dumps(args).encode() + b"\n")
        return json.loads(sock.makefile("rb").readline())


def serve(key, mode):
    path = STATE / (name(key) + ".sock")
    with socket.socket(socket.AF_UNIX) as sock, sync_playwright() as pw:
        sock.bind(str(path))
        sock.listen()
        sock.settimeout(0.25)
        try:
            b, engine = connect(pw, mode)
            ctx = b.new_context(
                viewport=dict(width=1920, height=1080),
                device_scale_factor=2,
                service_workers="block",
            )
            allowed = set()
            ctx.route(
                "**/*",
                lambda rt: (
                    rt.continue_()
                    if rt.request.method in ("GET", "HEAD", "OPTIONS")
                    or (rt.request.method == "POST" and rt.request.url in allowed)
                    else rt.abort()
                ),
            )
            ctx.route_web_socket("**/*", lambda ws: ws.close())
            page = ctx.new_page()
            page.set_default_timeout(8000)
            refs = {}
            steps = []
            url = None
            events = []
            page.on("console", lambda m: events.append("console " + m.type))
            page.on(
                "response",
                lambda a: events.append(str(a.status) + " " + safe_path(a.url)),
            )
            deadline = time.monotonic() + 1800
            try:
                while time.monotonic() < deadline and not page.is_closed():
                    try:
                        conn, _ = sock.accept()
                    except TimeoutError:
                        # Dispatch Playwright network callbacks between CLI commands.
                        page.wait_for_timeout(25)
                        continue
                    deadline = time.monotonic() + 1800
                    with conn:
                        cmd = None
                        conn.settimeout(30)
                        try:
                            cmd, *args = json.loads(conn.makefile("rb").readline(65536))
                            msg = engine
                            ok = True
                            if cmd == "open":
                                valid(args[0])
                                url = args[0]
                                refs.clear()
                                steps.clear()
                                events.clear()
                                page.goto(
                                    url, wait_until="domcontentloaded", timeout=20000
                                )
                            elif cmd == "snapshot":
                                refs.clear()
                                lines = []
                                for i, el in enumerate(
                                    page.locator(
                                        "button,a,input,select,textarea,[role=button],[role=tab]"
                                    ).all()[:150]
                                ):
                                    if not el.is_visible():
                                        continue
                                    key = "e" + str(i + 1)
                                    label, selector = el.evaluate(
                                        """e=>{let p=[],a=e;while(a){if(a.id){p.unshift('#'+CSS.escape(a.id));break}p.unshift(a.localName+':nth-child('+(a.parentElement?[...a.parentElement.children].indexOf(a)+1:1)+')');a=a.parentElement}return [(e.getAttribute('aria-label')||e.innerText||e.placeholder||e.localName).slice(0,80),p.join('>')]}"""
                                    )
                                    refs[key] = (el.element_handle(), selector)
                                    lines.append(key + " " + label)
                                msg = "\n".join(lines)
                            elif cmd in ("click", "fill"):
                                el, selector = refs[args[0]]
                                if cmd == "click":
                                    el.click()
                                else:
                                    el.fill(args[1])
                                steps.append({cmd: selector})
                                refs.clear()
                            elif cmd == "allow-login":
                                valid(args[0])
                                if (
                                    not args[0].startswith("https://")
                                    or "?" in args[0]
                                    or "#" in args[0]
                                ):
                                    raise ValueError()
                                allowed.add(args[0])
                            elif cmd == "lock":
                                allowed.clear()
                            elif cmd == "verify":
                                cfg = read(casefile(args[0]))
                                if (
                                    not url
                                    or urllib.parse.urlsplit(cfg["url"])[:2]
                                    != urllib.parse.urlsplit(url)[:2]
                                ):
                                    raise ValueError()
                                receipts = []
                                ok = run(b, engine, cfg, ctx.storage_state(), receipts)
                                msg = ("PASS " if ok else "FAIL ") + receipts[0]
                            elif cmd == "save":
                                cfg = dict(
                                    name=name(args[0]),
                                    url=url,
                                    steps=steps + [{"visible": args[1]}],
                                )
                                recordable(cfg)
                                with (STATE / "cases" / (cfg["name"] + ".json")).open(
                                    "x"
                                ) as f:
                                    json.dump(cfg, f)
                            elif cmd == "screenshot":
                                p = OUT / (uuid.uuid4().hex + ".png")
                                shot(page, p, args)
                                msg = str(p)
                            elif cmd in ("network", "console"):
                                msg = "\n".join(
                                    e
                                    for e in events[-200:]
                                    if e.startswith("console") == (cmd == "console")
                                )
                            elif cmd == "close":
                                ctx.close()
                            elif cmd != "ping":
                                raise ValueError()
                        except Exception as e:
                            msg = type(e).__name__
                            ok = False
                        conn.sendall(json.dumps([ok, msg]).encode() + b"\n")
                        if cmd == "close":
                            break
            finally:
                if ctx.pages:
                    ctx.close()
        finally:
            path.unlink(missing_ok=True)


def session(a):
    key = name(a.session)
    path = STATE / (key + ".sock")
    if a.action == "list":
        for p in STATE.glob("*.sock"):
            try:
                print(p.stem, send(p, ["ping"])[1])
            except OSError:
                print(p.stem, "stale")
        return True
    if a.action == "create":
        if path.exists():
            try:
                send(path, ["ping"])
                print("already active")
                return False
            except ConnectionRefusedError:
                path.unlink()
        proc = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "_serve", key, a.engine],
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(180):
            if proc.poll() is not None:
                return False
            if path.exists():
                break
            time.sleep(0.1)
        a.action = "ping"
    if a.action == "fill" and len(a.args) != 1:
        raise ValueError()
    if a.action == "fill":
        a.args.append(sys.stdin.readline().rstrip("\n"))
    ok, msg = send(path, [a.action, *a.args])
    print(msg)
    return ok


def main():
    for k in ["NO_PROXY", "no_proxy"]:
        os.environ[k] = "127.0.0.1,localhost," + os.getenv(k, "")
    if sys.argv[1:2] == ["_serve"]:
        return serve(*sys.argv[2:]) or True
    parser = argparse.ArgumentParser(prog="bv")
    parser.add_argument(
        "--engine",
        choices=["cdp", "auto", "local"],
        default=os.getenv("BV_ENGINE", "cdp" if os.getenv("CDP") else "local"),
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    s = sub.add_parser("session")
    s.add_argument(
        "action",
        choices="list create close open snapshot click fill screenshot network console verify save allow-login lock".split(),
    )
    s.add_argument("session", nargs="?", default="default")
    s.add_argument("args", nargs="*")
    s = sub.add_parser("diff")
    s.add_argument("before")
    s.add_argument("after")
    s.add_argument("--limit", type=float, default=0)
    sub.add_parser("history").add_argument("case")
    s = sub.add_parser("test")
    s.add_argument("case", nargs="?")
    s.add_argument("--suite")
    s = sub.add_parser("run")
    s.add_argument("url")
    s.add_argument("--har")
    s.add_argument("--trace-ids", action="store_true")
    s.add_argument("--ready")
    s.add_argument("--save")
    s.add_argument("--scale", type=float, default=2)
    s.add_argument("--size", default="1920x1080")
    s.add_argument("--matrix", action="store_true")
    s.add_argument("--dark", action="store_true")
    s.add_argument("--strict", action="store_true")
    s.add_argument("--mask", action="append", default=[])
    s.add_argument("--steps", type=read, default=[])
    a = parser.parse_args()
    if getattr(a, "har", None) and (a.matrix or a.save):
        raise ValueError()
    if a.cmd == "run" and (
        not 0 < a.scale <= 4
        or not re.fullmatch(r"[1-9][0-9]{1,4}x[1-9][0-9]{1,4}", a.size)
    ):
        parser.error("Invalid viewport or scale")
    if a.cmd == "run":
        valid(a.url)
    if a.cmd == "session":
        return session(a)
    if a.cmd == "diff":
        return compare(a.before, a.after, a.limit)
    if a.cmd == "history":
        return history(a.case)
    with sync_playwright() as p:
        b, engine = connect(p, a.engine)
        if a.cmd == "doctor":
            c = b.new_context(no_viewport=True)
            try:
                t = c.new_page()
                print(engine, b.version, t.evaluate("()=>[screen.width,screen.height]"))
                t.set_content("<button>OK</button>")
                return t.get_by_role("button").is_visible()
            finally:
                c.close()
        if a.cmd == "test":
            files = (
                [casefile(a.case)]
                if a.case
                else [
                    q
                    for root in (ROOT, STATE)
                    for q in (root / "cases").glob("*.json")
                    if a.suite and read(q).get("suite") == a.suite
                ]
            )
            if not files:
                raise ValueError("empty suite")
            cases = [read(q) for q in files]
        else:
            cfg = dict(
                name=name(a.save or "adhoc"),
                url=a.url,
                ready=a.ready,
                har=a.har,
                trace_ids=a.trace_ids,
                steps=a.steps,
                scale=a.scale,
                mask=a.mask,
                strict=a.strict,
                theme="dark" if a.dark else "light",
                size=list(map(int, a.size.split("x"))),
            )
            if a.save:
                recordable(cfg)
                with (STATE / "cases" / (cfg["name"] + ".json")).open("x") as f:
                    json.dump(cfg, f)
            cases = [
                dict(cfg, size=size)
                for size in (
                    [[390, 844], [768, 1024], [1440, 900], [1920, 1080]]
                    if a.matrix
                    else [cfg["size"]]
                )
            ]
        return all([run(b, engine, c) for c in cases])


if __name__ == "__main__":
    try:
        sys.exit(0 if main() else 1)
    except Exception as e:
        print(
            "ERROR",
            type(e).__name__,
            "Check installation, endpoint, paths and case format.",
            file=sys.stderr,
        )
        sys.exit(2)
