"""Stop hook (user-level): if this turn changed agent/token tooling in the project repo
(AGENTS.md, CLAUDE.md, PROJECT_MAP.md, .claude/**, docs/SESSION_HANDOFF.md, token/map
scripts) but no file in the AI optimization guide changed, remind the model once
({"decision": "block"}) to record the reusable lesson in the guide.

- Turn start: timestamp of the last human prompt in the transcript (same rule as DBS
  changelog_guard.py), minus 2 s. Older uncommitted files are not counted.
- Guide location: env AI_REHBER_DIR, else this script's parent folder.
- Silent when stop_hook_active is true, when the project is the guide itself, or on any error.
Standard library only.
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

GUIDE = Path(os.environ.get("AI_REHBER_DIR") or Path(__file__).resolve().parents[1])
SLACK_SECONDS = 2
WATCH = re.compile(r"^(AGENTS\.md|CLAUDE\.md|PROJECT_MAP\.md|docs/SESSION_HANDOFF\.md"
                   r"|\.claude/.+|scripts/[^/]*(token|map_check)[^/]*)$")
SKIP = re.compile(r"^\.claude/(settings\.local|token-usage/(reports|outputs)/)")


def is_human_prompt(row):
    if row.get("type") != "user" or row.get("isMeta") or row.get("isCompactSummary"):
        return False
    content = (row.get("message") or {}).get("content")
    if isinstance(content, list):
        if any(isinstance(p, dict) and p.get("type") == "tool_result" for p in content):
            return False
    elif not isinstance(content, str):
        return False
    return (row.get("origin") or {}).get("kind") == "human" or row.get("promptSource") is not None


def turn_start(transcript_path):
    lines = Path(transcript_path).read_text(encoding="utf-8", errors="replace").splitlines()
    for line in reversed(lines):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if is_human_prompt(row) and row.get("timestamp"):
            return datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).timestamp()
    return None


def git_root(cwd):
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True,
                         text=True, encoding="utf-8", errors="replace", timeout=10)
    return Path(out.stdout.strip()) if out.returncode == 0 and out.stdout.strip() else None


def changed_since(root, start):
    out = subprocess.run(["git", "status", "--porcelain", "-z", "--untracked-files=all"], cwd=root,
                         capture_output=True, text=True, encoding="utf-8", errors="replace",
                         timeout=15).stdout
    entries, files, i = out.split("\0"), [], 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        status, path = entry[:2], entry[3:]
        if "R" in status or "C" in status:
            i += 1
        if "D" in status:
            continue
        try:
            if os.path.getmtime(root / path) >= start:
                files.append(path)
        except OSError:
            continue
    return files


def guide_touched(start):
    for dirpath, dirnames, filenames in os.walk(GUIDE):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
        for name in filenames:
            try:
                if os.path.getmtime(os.path.join(dirpath, name)) >= start:
                    return True
            except OSError:
                continue
    return False


def main():
    try:
        data = json.load(sys.stdin)
        if data.get("stop_hook_active") or not GUIDE.is_dir():
            return
        root = git_root(data.get("cwd") or os.getcwd())
        if root is None or root.resolve() == GUIDE.resolve():
            return
        start = turn_start(data.get("transcript_path") or "")
        if start is None:
            return
        start -= SLACK_SECONDS
        hits = [p for p in changed_since(root, start) if WATCH.match(p) and not SKIP.match(p)]
        if not hits or guide_touched(start):
            return
        sample = ", ".join(hits[:3]) + (f" (+{len(hits) - 3})" if len(hits) > 3 else "")
        reason = (f"[rehber] Bu turda ajan/token duzeni degisti ({sample}) ama AI Optimizasyon rehberi "
                  f"({GUIDE.as_posix()}) guncellenmedi. Tekrar kullanilabilir bir ders varsa README'deki madde "
                  "formatiyla ilgili bolume ekle (dis kaynak ise once kullaniciyla karara bagla); yoksa "
                  "ya da is suruyorsa tek cumleyle belirtip bitir.")
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    except Exception:
        pass


if __name__ == "__main__":
    main()
