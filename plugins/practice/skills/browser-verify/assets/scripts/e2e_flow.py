"""Compatibility entrypoint. Run the v2 verifier in a fresh context."""

import os
import sys
from pathlib import Path
from urllib.parse import urljoin

if len(sys.argv) != 2:
    sys.exit("usage: e2e_flow.py URL")
url = urljoin(os.getenv("BASE_URL", "").rstrip("/") + "/", sys.argv[1])
if os.getenv("OUT_DIR"):
    os.environ["BV_OUT"] = os.environ["OUT_DIR"]
os.execv(
    sys.executable, [sys.executable, str(Path(__file__).with_name("bv.py")), "run", url]
)
