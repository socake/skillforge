import os
import sys
from pathlib import Path

os.execv(
    sys.executable, [sys.executable, str(Path(__file__).with_name("bv.py")), "doctor"]
)
