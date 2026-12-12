"""Read-only: DBS transcripts -> one row per human prompt (JSON lines) for task/quality analysis.

Usage: python -I extract.py <dbs_root> <transcript_dir> <out.jsonl>
"""
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

ROOT, TDIR, OUT = sys.argv[1:4]
PATHS = ["AGENTS.md", "PROJECT_MAP.md", ".claude/settings.json", ".claude/agents", ".claude/token-usage"]
# Same classifier as scripts/token_regime_report.py (4516a35)
META = re.compile(r"token|oturum karar|yeni oturum|skill|agents\.md|project_map|hook|maliyet|cache|harita|\bmap\b|map-check|cevir|çevir|translate|changelog|rehber|ajan", re.I)
GIT = re.compile(r"commit|push|merge|birle[sş]tir|yede[gğk]", re.I)
BRIEF = re.compile(r"\(from the session that started this one\)", re.I)
UI = re.compile(r"tasar(?!ruf)|sayfa|buton|versiyon|dashboard|panel|\bui\b|tema|palet|kenar|görün|renk|men[uü]|liste|form", re.I)
TEST_CMD = re.compile(r"(?:php artisan test|vendor/bin/(?:pest|phpunit)|composer (?:test|verify|ui-check))\b")
ANSI = re.compile(r"\x1b\[[0-9;]*m")

log = subprocess.run(["git", "-C", ROOT, "log", "--reverse", "--format=%cI|%h|%s", "--"] + PATHS,
                     capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
regimes = [("baseline", datetime(2000, 1, 1, tzinfo=timezone.utc))]
for row in log:
    t, h, s = row.split("|", 2)
    if re.match(r"(chore|docs)(\(.+\))?:", s) and "initialize" not in s:
        regimes.append((h, datetime.fromisoformat(t).astimezone(timezone.utc)))


def regime_of(ts):
    idx = 0
    for i, (_, t) in enumerate(regimes):
        if ts >= t:
            idx = i
    return idx


def units(u):
    return (u.get("input_tokens", 0) + 0.1 * u.get("cache_read_input_tokens", 0)
            + 2 * u.get("cache_creation_input_tokens", 0) + 5 * u.get("output_tokens", 0))


def text_of(content):
    if isinstance(content, str):
        return content
    return " ".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")


rows = []
for path in sorted(glob.glob(os.path.join(TDIR, "*.jsonl"))):
    sid = os.path.basename(path)[:8]
    cur, seen, last_cat, tests = None, set(), "other", {}
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("isSidechain"):
            continue
        t = d.get("type")
        if t == "user" and not d.get("isMeta"):
            c = d["message"]["content"]
            if isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
                for x in c:
                    if isinstance(x, dict) and x.get("type") == "tool_result" and x.get("tool_use_id") in tests and cur:
                        body = ANSI.sub("", text_of(x.get("content") or "") if not isinstance(x.get("content"), str) else x["content"])
                        fail = re.search(r"\b[1-9]\d* failed|\bFAILED\b|\b[1-9]\d* failures", body)
                        ok = re.search(r"\d+ passed|\b0 failures", body)
                        cur["tests"].append("fail" if fail else ("pass" if ok else "?"))
                continue
            txt = re.sub(r"<system-reminder>.*?</system-reminder>", "", text_of(c), flags=re.S).strip()
            if not txt or txt.startswith(("<command-", "<local-command", "Caveat:")):
                continue
            if txt.startswith("This session is being continued"):
                cat = "compact"
            elif len(txt) < 150 and GIT.search(txt):
                cat = "git"
            elif txt.startswith(("<task-notification", "<side-sessions-event")) or len(txt) < 40:
                cat = last_cat
            else:
                skip = {"agents.md", "project_map", "changelog", "map"} if BRIEF.search(txt) else set()
                m = len(set(x.lower() for x in META.findall(txt)) - skip)
                u = len(set(x.lower() for x in UI.findall(txt)))
                cat = "meta" if m and m >= u else ("ui" if u else "other")
            if cat != "compact":
                last_cat = cat
            ts = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
            cur = {"sid": sid, "ts": ts.isoformat(), "reg": regime_of(ts), "cat": cat, "calls": 0, "units": 0.0,
                   "finish": False, "tests": [], "event": txt.startswith(("<task-notification", "<side-sessions-event")),
                   "txt": re.sub(r"\s+", " ", txt)[:240]}
            rows.append(cur)
            continue
        if t != "assistant" or cur is None:
            continue
        m = d["message"]
        for c in m.get("content") or []:
            if not isinstance(c, dict) or c.get("type") != "tool_use":
                continue
            inp = c.get("input") or {}
            if c.get("name") in ("Edit", "Write") and str(inp.get("file_path", "")).endswith("CHANGELOG.md"):
                cur["finish"] = True
            if c.get("name") == "Bash":
                cmd = inp.get("command", "")
                if "CHANGELOG.md" in cmd and re.search(r"changelog_add|>>|sed -i|python", cmd):
                    cur["finish"] = True
                if TEST_CMD.search(cmd):
                    tests[c["id"]] = True
        mid = m.get("id")
        if mid and mid not in seen and m.get("usage"):
            seen.add(mid)
            cur["calls"] += 1
            cur["units"] += units(m["usage"])

with open(OUT, "w", encoding="utf-8") as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(rows), "prompts; regimes:", len(regimes))
