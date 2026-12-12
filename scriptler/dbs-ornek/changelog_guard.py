"""Stop kancasi: bu turda repo dosyalari degisti ama CHANGELOG.md degismediyse modeli
bir kez uyarir ({"decision": "block"}). Token tasarrufu degil, kalite icindir.

- Tur baslangici: transcript'teki son insan mesajinin zamani. Ondan once degisen
  (oturum oncesinden kalan commit'siz) dosyalar sayilmaz.
- Sayilmayanlar: .claude/token-usage/{reports,outputs}/, .claude/settings.local* (yerel ayar
  ve yedekleri), storage/, *.sqlite, silinen dosyalar.
- stop_hook_active true ise hic calismaz (sonsuz dongu yok).
Hata olursa sessizce cikar; oturumu asla engellemez.
"""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_PREFIXES = (".claude/token-usage/reports/", ".claude/token-usage/outputs/", "storage/",
                 ".claude/settings.local")  # machine-local settings and their backups
SLACK_SECONDS = 2


def is_human_prompt(row):
    """Same rule as token_report.py: a typed prompt, not a tool result or meta row."""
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


def changed_files():
    out = subprocess.run(["git", "status", "--porcelain", "-z", "--untracked-files=all"], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15).stdout
    entries, files = out.split("\0"), []
    i = 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        status, path = entry[:2], entry[3:]
        if "R" in status or "C" in status:
            i += 1  # -z puts the rename source in the next field
        if "D" in status or path.startswith(SKIP_PREFIXES) or path.endswith(".sqlite"):
            continue
        files.append(path)
    return files


def main():
    try:
        data = json.load(sys.stdin)
        if data.get("stop_hook_active"):
            return
        start = turn_start(data.get("transcript_path") or "")
        if start is None:
            return
        start -= SLACK_SECONDS
        recent = []
        for path in changed_files():
            try:
                if os.path.getmtime(ROOT / path) >= start:
                    recent.append(path)
            except OSError:
                continue
        if "CHANGELOG.md" in recent or not recent:
            return
        sample = ", ".join(recent[:3]) + (f" (+{len(recent) - 3})" if len(recent) > 3 else "")
        reason = (f"[changelog] Bu turda degisen dosyalar var ({sample}) ama CHANGELOG.md guncellenmedi. "
                  "Is bittiyse AGENTS.md formatinda en uste kayit ekle; is suruyorsa (kullanicidan cevap "
                  "bekleniyorsa) kayit eklemeden tek cumleyle bitir.")
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    except Exception:
        pass


if __name__ == "__main__":
    main()
