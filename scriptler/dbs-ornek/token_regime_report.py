"""Compare token cost before/after each token-saving change (aggregates only).

Regimes = commits that touched the token rules/tooling (AGENTS.md, PROJECT_MAP.md,
.claude/settings.json, .claude/agents, .claude/token-usage). Every prompt in the
project's transcripts is placed in the regime active at its time and grouped by a
rough task type from the prompt text. Also prints the running cost of hook notes.

Usage: python scripts/token_regime_report.py [transcript_dir]   (or: composer token-regimes)
Units: input 1, cache read 0.1, cache write 2, output 5 (same as token_report.py).
Caveats: commit time is used as the switch time; task type is keyword-based.
"""
import collections
import glob
import json
import os
import re
import statistics as st
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = [a for a in sys.argv[1:] if a != "--list"]
LIST = "--list" in sys.argv[1:]  # print each prompt's regime, type and first words to check the classifier
TDIR = ARGS[0] if ARGS else os.path.join(
    os.path.expanduser("~"), ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", ROOT))
PATHS = ["AGENTS.md", "PROJECT_MAP.md", ".claude/settings.json", ".claude/agents", ".claude/token-usage"]
# Bare "oturum"/"session"/"commit" dropped: they match UI prompts ("admin oturumunda", session briefs, "commit et").
META = re.compile(r"token|oturum karar|yeni oturum|skill|agents\.md|project_map|hook|maliyet|cache|harita|\bmap\b|map-check|cevir|çevir|translate|changelog|rehber|ajan", re.I)
GIT = re.compile(r"commit|push|merge|birle[sş]tir|yede[gğk]", re.I)
BRIEF = re.compile(r"\(from the session that started this one\)", re.I)
UI = re.compile(r"tasar(?!ruf)|sayfa|buton|versiyon|dashboard|panel|\bui\b|tema|palet|kenar|görün|renk|men[uü]|liste|form", re.I)
# Finish-step command patterns: project helpers vs the manual commands they replace (see AGENTS.md Writing/Finish).
PATTERNS = [
    ("cl_helper", re.compile(r"changelog-add|changelog_add\.py")),
    ("cl_manual", re.compile(r"CHANGELOG")),
    ("verify", re.compile(r"composer verify|verify\.py")),
    ("chk_manual", re.compile(r"artisan test|map-check|map_check\.py|npm run build|view:cache")),
    ("sub_py", re.compile(r"scripts/sub\.py")),
    ("py_edit", re.compile(r"python[^\n]*<<[\s\S]*\.replace\(")),
]
HELPER_OF = {"cl_manual": "cl_helper", "chk_manual": "verify", "py_edit": "sub_py"}
HOOK_NOTES = ("UserPromptSubmit", "PostToolUse:Bash", "PostToolUse:Read")

log = subprocess.run(["git", "-C", ROOT, "log", "--reverse", "--format=%cI|%h|%s", "--"] + PATHS,
                     capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
regimes = [("baseline", datetime(2000, 1, 1, tzinfo=timezone.utc))]
for row in log:
    t, h, s = row.split("|", 2)
    if not re.match(r"(chore|docs)(\(.+\))?:", s) or "initialize" in s:
        continue  # feature commits also touch PROJECT_MAP.md; only tooling/rule commits start a regime
    regimes.append((f"{h} {s[:34]}", datetime.fromisoformat(t).astimezone(timezone.utc)))


def regime_of(ts):
    name = "R0 " + regimes[0][0]
    for i, (n, t) in enumerate(regimes):
        if ts >= t:
            name = f"R{i} {n}"
    return name


def units(u):
    return (u.get("input_tokens", 0) + 0.1 * u.get("cache_read_input_tokens", 0)
            + 2 * u.get("cache_creation_input_tokens", 0) + 5 * u.get("output_tokens", 0))


prompts, hook_tok, hook_cost = [], 0.0, 0.0
for path in glob.glob(os.path.join(TDIR, "*.jsonl")):
    cur, seen, last_cat, events = None, set(), "other", []
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("isSidechain"):
            continue
        t = d.get("type")
        if t == "attachment":
            a = d.get("attachment", {})
            if a.get("type") == "hook_additional_context" and a.get("hookName", "").startswith(HOOK_NOTES):
                events.append(len(str(a.get("content"))) / 3.5)
            continue
        if t == "user" and not d.get("isMeta"):
            c = d["message"]["content"]
            if isinstance(c, list) and any(x.get("type") == "tool_result" for x in c):
                continue
            txt = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c if x.get("type") == "text")
            txt = re.sub(r"<system-reminder>.*?</system-reminder>", "", txt, flags=re.S).strip()
            if not txt or txt.startswith(("<command-", "<local-command", "Caveat:")):
                continue
            if txt.startswith("This session is being continued"):
                cat = "compact"
            elif len(txt) < 150 and GIT.search(txt):
                cat = "git"
            elif txt.startswith(("<task-notification", "<side-sessions-event")) or len(txt) < 40:
                cat = last_cat  # short approval or event: same task type as before
            else:
                # Session briefs always cite AGENTS.md/PROJECT_MAP/CHANGELOG as workflow boilerplate, not as the topic.
                skip = {"agents.md", "project_map", "changelog", "map"} if BRIEF.search(txt) else set()
                m = len(set(x.lower() for x in META.findall(txt)) - skip)
                u = len(set(x.lower() for x in UI.findall(txt)))
                cat = "meta" if m and m >= u else ("ui" if u else "other")
            if cat != "compact":
                last_cat = cat
            ts = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
            cur = {"reg": regime_of(ts), "cat": cat, "calls": 0, "units": 0.0, "ctx": [], "cw": 0.0, "out": 0.0,
                   "txt": re.sub(r"\s+", " ", txt)[:90], "pat": collections.Counter(), "finish": False}
            prompts.append(cur)
            continue
        if t != "assistant" or cur is None:
            continue
        m = d["message"]
        for c in m.get("content") or []:  # tool calls may sit on later lines of the same message id
            if not isinstance(c, dict) or c.get("type") != "tool_use":
                continue
            inp = c.get("input") or {}
            if c.get("name") in ("Edit", "Write") and str(inp.get("file_path", "")).endswith("CHANGELOG.md"):
                cur["pat"]["cl_manual"] += 1
                cur["finish"] = True
            if c.get("name") not in ("Bash", "PowerShell"):
                continue
            cmd = inp.get("command", "")
            hits = {n for n, rx in PATTERNS if rx.search(cmd)}
            hits -= {m_ for m_, h in HELPER_OF.items() if h in hits}  # a helper call is not also a manual one
            for n in hits:
                cur["pat"][n] += 1
            if hits & {"cl_helper"} or ("cl_manual" in hits and re.search(r"write|<<|sed -i", cmd)):
                cur["finish"] = True
        if m.get("id") in seen or m.get("model") == "<synthetic>":
            continue
        seen.add(m.get("id"))
        u = m.get("usage", {})
        cur["calls"] += 1
        cur["units"] += units(u)
        cur["cw"] += 2 * u.get("cache_creation_input_tokens", 0)
        cur["out"] += 5 * u.get("output_tokens", 0)
        cur["ctx"].append(u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0))
        events.append(None)
    # a hook note is written to cache once, then re-read on every later call
    for i, e in enumerate(events):
        if e is not None:
            later = sum(1 for x in events[i:] if x is None)
            hook_tok += e
            hook_cost += 2 * e + 0.1 * e * later

sub = collections.Counter()
for p in glob.glob(os.path.join(TDIR, "*", "subagents", "*.jsonl")):
    seen = set()
    for line in open(p, encoding="utf-8"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        m = d.get("message") or {}
        if d.get("type") == "assistant" and m.get("id") not in seen:
            seen.add(m.get("id"))
            sub[m.get("model") or "?"] += units(m.get("usage", {}))

prompts = [p for p in prompts if p["calls"]]
total = sum(p["units"] for p in prompts)
print(f"prompts {len(prompts)}, calls {sum(p['calls'] for p in prompts)}, units {total / 1e6:.2f}M")
print("sub-agent units by model:", {k: round(v) for k, v in sub.items()})
print(f"hook notes in context: ~{hook_tok:.0f} tokens, running cost ~{hook_cost:.0f} units ({100 * hook_cost / max(total, 1):.2f}%)")


def table(title, key):
    groups = collections.defaultdict(list)
    for p in prompts:
        groups[key(p)].append(p)
    print(f"\n== {title}")
    print(f"{'group':48} {'n':>3} {'calls':>5} {'u/call':>7} {'ctx':>6} {'cw%':>5} {'out%':>5} {'calls/p':>7} {'med u/p':>8}")
    for k in sorted(groups, key=lambda s: (int(re.match(r"R(\d+)", s).group(1)) if s.startswith("R") else 0, s)):
        ps = groups[k]
        calls = sum(p["calls"] for p in ps)
        un = sum(p["units"] for p in ps)
        ctx = st.mean(c for p in ps for c in p["ctx"])
        print(f"{k[:48]:48} {len(ps):>3} {calls:>5} {un / calls:>7.0f} {ctx / 1000:>5.0f}k {100 * sum(p['cw'] for p in ps) / un:>5.1f} "
              f"{100 * sum(p['out'] for p in ps) / un:>5.1f} {calls / len(ps):>7.1f} {st.median(p['units'] for p in ps):>8.0f}")


table("by regime", lambda p: p["reg"])
table("by regime x task type", lambda p: f"{p['reg'].split(' ')[0]} {p['cat']}")
table("by task type", lambda p: p["cat"])

# Finish prompts = prompts that wrote a CHANGELOG entry. Helper adoption shows as helper > manual counts.
print("\n== finish prompts (wrote CHANGELOG) and finish-command patterns per prompt")
names = [n for n, _ in PATTERNS]
print(f"{'regime':8} {'n':>3} {'med calls':>9} " + " ".join(f"{n:>10}" for n in names))
by = collections.defaultdict(list)
for p in prompts:
    if p["finish"]:
        by[p["reg"].split(" ")[0]].append(p)
for r in sorted(by, key=lambda s: int(s[1:])):
    ps = by[r]
    print(f"{r:8} {len(ps):>3} {st.median(p['calls'] for p in ps):>9.0f} "
          + " ".join(f"{sum(p['pat'][n] for p in ps) / len(ps):>10.2f}" for n in names))

if LIST:
    print("\n== prompts")
    for p in prompts:
        print(f"{p['reg'][:2]} {p['cat']:7} {p['calls']:3} {p['txt']}")
