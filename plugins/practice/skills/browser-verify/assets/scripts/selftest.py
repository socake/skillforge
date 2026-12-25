"""Real Chromium, disposable loopback HTTP app and synthetic data only."""

import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

os.umask(0o077)
base = Path(os.getenv("BV_OUT", Path.home() / "browser-verify-output/v2"))
base.mkdir(parents=True, exist_ok=True)
out = Path(tempfile.mkdtemp(prefix="checks-", dir=base))


class Handler(BaseHTTPRequestHandler):
    writes = 0

    def log_message(self, *a):
        pass

    def do_POST(self):
        Handler.writes += 1
        self.send_error(403)

    def do_GET(self):
        self.send_response(200)
        self.send_header(
            "Content-Type",
            "application/json" if self.path.startswith("/api") else "text/html",
        )
        self.send_header("X-Request-Id", "sample-12345")
        self.end_headers()
        if self.path.startswith("/api"):
            self.wfile.write(b'{"count":42}')
            return
        self.wfile.write(
            b"""<link rel=icon href="data:,"><h1>Dashboard</h1><button id=go onclick="document.querySelector('p').hidden=false">Inspect</button><p hidden>OK</p><strong id=n></strong><script>fetch('/api?test=redactioncheck').then(r=>r.json()).then(d=>n.textContent=d.count)</script>"""
        )
        if self.path == "/transition":
            self.wfile.write(
                b'<style>@keyframes fade {to {opacity:0;visibility:hidden}}</style><div style="position:fixed;inset:0;animation:fade 850ms forwards"></div>'
            )
        if self.path == "/bad":
            self.wfile.write(
                b'<script>console.error("redactioncheck");fetch("/write",{method:"POST"})</script><button style="width:2000px">wide</button>'
            )
        if self.path == "/other":
            self.wfile.write(b"<h2>New row</h2>")


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}"


def call(*args, code=0):
    p = subprocess.run(
        [
            sys.executable,
            str(Path(__file__).with_name("bv.py")),
            "--engine",
            "local",
            *args,
        ],
        env=dict(os.environ, BV_OUT=str(out)),
        capture_output=True,
        text=True,
        timeout=60,
    )
    print(p.stdout.strip(), flush=True)
    assert p.returncode == code, (p.returncode, p.stderr)
    return p.stdout.strip()


def check(path, code=0, field="count"):
    f = out / "steps.json"
    f.write_text(
        json.dumps(
            [
                {"api": "#n", "path": "/api", "field": field},
                {"click": "#go"},
                {"text": "p", "value": "OK"},
            ]
        )
    )
    folder = Path(
        call(
            "run",
            url + path,
            "--trace-ids",
            "--strict",
            "--size",
            "800x600",
            "--scale",
            "1",
            "--ready",
            "#n",
            "--steps",
            f,
            code=code,
        ).split()[-1]
    ).parent
    data = (folder / "result.json").read_text()
    assert (
        "redactioncheck" not in data
        and "redactioncheck" not in (folder / "index.html").read_text()
    )
    return folder, json.loads(data)


check("/transition")
a, r = check("/")
assert r["network"][0]["ids"]["x-request-id"] == "sample-12345"
b, _ = check("/other")
call("diff", a, a)
call("diff", a, b, code=1)
_, r = check("/bad", 1)
assert (
    set(["console.error", "blocked POST", "layout"]) <= set(r["errors"])
    and Handler.writes == 0
)
_, r = check("/", 1, "missing")
assert "KeyError" in str(r["errors"])
key = out.name
call("session", "create", key)
try:
    call("session", "open", key, url)
    assert "Inspect" in call("session", "snapshot", key)
    call("session", "click", key, "e1")
    call("session", "screenshot", key)
finally:
    call("session", "close", key)
server.shutdown()
print("PASS selftest", out)
