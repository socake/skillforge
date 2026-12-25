"""Run a suite with process exit status and JUnit output."""

import json
import os
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

os.umask(0o077)
out = Path(os.environ.get("BV_OUT", Path.home() / "browser-verify-output/v2")) / (
    "ci-" + uuid.uuid4().hex[:10]
)
out.mkdir(parents=True)
rc = subprocess.call(
    [
        sys.executable,
        str(Path(__file__).with_name("bv.py")),
        "test",
        "--suite",
        sys.argv[1] if len(sys.argv) > 1 else "smoke",
    ],
    env=dict(os.environ, BV_OUT=str(out), BV_ENGINE=os.getenv("BV_ENGINE", "local")),
)
root = ET.Element("testsuite", name="browser-verify")
for f in sorted(out.glob("*/result.json")):
    r = json.loads(f.read_text())
    case = ET.SubElement(
        root, "testcase", name=r["case"], time=str(round(r["ended"] - r["started"], 3))
    )
    if r["status"] != "PASS":
        ET.SubElement(case, "failure").text = str(r["errors"])
if rc == 2 or not len(root):
    ET.SubElement(
        ET.SubElement(root, "testcase", name="runner"), "error"
    ).text = "runner failed"
root.set("tests", str(len(root)))
root.set("failures", str(len(root.findall(".//failure"))))
root.set("errors", str(len(root.findall(".//error"))))
ET.ElementTree(root).write(out / "junit.xml", encoding="utf-8")
print(out / "junit.xml")
sys.exit(rc or int(bool(root.findall(".//error") or root.findall(".//failure"))))
