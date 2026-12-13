#!/usr/bin/env python3
"""Validate the task set BEFORE using it to grade any model.

Run this after editing a task spec. The E1 experiment shipped a wrong answer key
(R05) that made every model look wrong on a case where the key itself was at
fault; E2 shipped two specs whose ambiguity looked like model failure
(S3 window boundary, L1 handler signature). Both cost a full re-run to catch.

Original docstring:
Validate the E2 task set before using it to grade anyone.

The R05 lesson from E1: an unvalidated answer key silently reports model
failure when the key is what's wrong. Here the main agent (opus) writes a
reference solution for every task; any task whose reference solution cannot
pass its own hidden tests has a broken spec or a broken test, and must be
fixed or dropped BEFORE the three arms run.
"""
import os, shutil, subprocess, sys, json, tempfile

PY = "/usr/bin/python3"  # miniconda python3 (sys.executable) has no pytest
HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.path.join(HERE, "fixtures/tasks")
REF = os.path.join(HERE, "fixtures/reference")


def run_one(tid):
    task_dir = os.path.join(TASKS, tid)
    ref_dir = os.path.join(REF, tid)
    if not os.path.isdir(ref_dir):
        return tid, "NO_REF", ""
    with tempfile.TemporaryDirectory() as tmp:
        ws = os.path.join(tmp, "ws")
        shutil.copytree(ref_dir, ws)
        shutil.copy(os.path.join(task_dir, "test_hidden.py"),
                    os.path.join(ws, "test_hidden.py"))
        p = subprocess.run([PY, "-m", "pytest", "-q", "test_hidden.py"],
                           cwd=ws, capture_output=True, text=True, timeout=180)
        return tid, ("PASS" if p.returncode == 0 else "FAIL"), (p.stdout + p.stderr)[-2500:]


if __name__ == "__main__":
    ids = sys.argv[1:] or [t["id"] for t in json.load(open(os.path.join(TASKS, "index.json")))]
    bad = 0
    for tid in ids:
        tid, status, out = run_one(tid)
        print(f"{tid:3} {status}")
        if status != "PASS":
            bad += 1
            print("   " + out.replace("\n", "\n   ")[-2000:])
    print(f"\n{len(ids)-bad}/{len(ids)} reference solutions pass")
    sys.exit(1 if bad else 0)
