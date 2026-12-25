"""Sanitized timing export. Never records headers, cookies, query or bodies."""

import os
import sys
import time
from pathlib import Path

if len(sys.argv) not in (2, 3):
    sys.exit("usage: capture_har.py URL [new-output.json]")
output = (
    sys.argv[2]
    if len(sys.argv) == 3
    else str(Path.home() / f"browser-verify-output/har/har-{time.time_ns()}.json")
)
os.execv(
    sys.executable,
    [
        sys.executable,
        str(Path(__file__).with_name("bv.py")),
        "run",
        sys.argv[1],
        "--har",
        output,
    ],
)
