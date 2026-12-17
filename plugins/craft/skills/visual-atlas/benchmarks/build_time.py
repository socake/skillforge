"""Paired cold CLI runs including all six diagrams and the browser check."""

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("baseline", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--candidate", type=Path, default=Path(__file__).resolve().parents[1]
    )
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    pair = [("baseline", args.baseline), ("candidate", args.candidate)]
    fixture = Path(__file__).parent / "fixtures/examples.json"
    values = {key: [] for key, _ in pair}
    for i in range(8):
        for k, skill in pair if i % 2 == 0 else pair[::-1]:
            dest = args.out / k / "atlas.html"
            t = time.monotonic()
            subprocess.run(
                [
                    sys.executable,
                    str(skill / "scripts/atlas.py"),
                    "build",
                    str(fixture),
                    str(dest),
                    "--no-cache",
                ],
                stdout=subprocess.DEVNULL,
                check=True,
                env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=""),
            )
            values[k].append(round((time.monotonic() - t) * 1000, 2))
        if (args.out / "baseline/atlas.html").read_bytes() != (
            args.out / "candidate/atlas.html"
        ).read_bytes():
            raise RuntimeError("HTML drift")
    (args.out / "times.json").write_text(json.dumps(values))
    print({k: statistics.median(v) for k, v in values.items()})


if __name__ == "__main__":
    main()
