"""Finish checks in one call with short output: build, view:cache, tests, map-check, git status.
Usage: composer verify [-- --filter X] [--skip build,view] [--only test,map]
Steps: build, view, test, map, git. A passing step prints one line; a failing step prints its last 30 lines.
Exit 1 if any step failed."""
import argparse
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--filter")
ap.add_argument("--skip", default="")
ap.add_argument("--only", default="")
a = ap.parse_args()

test = "php artisan test" + (f' --filter="{a.filter}"' if a.filter else "")
STEPS = [
    ("build", "npm run build", None),
    ("view", "php artisan view:cache", None),
    ("test", test, re.compile(r"^\s*(Tests:|Duration:)")),
    ("map", "python scripts/map_check.py", re.compile(r"PROJECT_MAP check")),
    ("git", "git status --short", None),
]
skip, only = set(filter(None, a.skip.split(","))), set(filter(None, a.only.split(",")))
failed = []
for name, cmd, keep in STEPS:
    if name in skip or (only and name not in only):
        continue
    t = time.time()
    p = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = re.sub(r"\x1b\[[0-9;]*m", "", p.stdout + p.stderr).splitlines()
    sec = f"{time.time() - t:.0f}s"
    if p.returncode:
        failed.append(name)
        print(f"FAIL {name} ({sec}): {cmd}")
        print("\n".join("  " + l for l in out[-30:]))
    elif name == "git":
        print(f"ok   git: {len(out)} changed" + ("".join("\n  " + l for l in out[:25])) + ("\n  ..." if len(out) > 25 else ""))
    else:
        info = "; ".join(l.strip() for l in out if keep and keep.search(l))
        print(f"ok   {name} ({sec})" + (f": {info}" if info else ""))
sys.exit(1 if failed else 0)
