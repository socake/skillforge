"""Legacy global tab cleanup disabled. Named bv sessions expire after 30 minutes."""

import os
import sys
from pathlib import Path

print("Close owned sessions with bv session close NAME", flush=True)
os.execv(
    sys.executable,
    [sys.executable, str(Path(__file__).with_name("bv.py")), "session", "list"],
)
