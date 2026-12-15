"""Short digest of failing `php artisan test` output: every failure's title, message, file:line and the
failing line, plus non-vendor stack frames and the Tests:/Duration: summary. Code snippets and vendor
frames are dropped. Returns None when the output has no FAILED blocks (callers fall back to the tail).
Used by scripts/verify.py and .claude/token-usage/output_guard.py.
CLI: php artisan test 2>&1 | python scripts/test_digest.py"""
import re
import sys

ANSI = re.compile(r"\x1b\[[0-9;]*m")
FAILED = re.compile(r"^\s*FAILED\s+(.+?)\s*$")
AT = re.compile(r"^\s*at\s+\S+:\d+\s*$")
ARROW = re.compile(r"^\s*➜\s*\d+▕")
SNIPPET = re.compile(r"^\s*\d+▕")
FRAME = re.compile(r"^\s*\d+\s{2,}(\S+:\d+)")
RULE = re.compile(r"^\s*─{10,}\s*$")
SUMMARY = re.compile(r"^\s*(Tests:|Duration:)")
MAX_FAILURES, MAX_MSG, MAX_FRAMES = 15, 8, 3


def digest(text):
    lines = ANSI.sub("", text).splitlines()
    blocks, cur = [], None
    for line in lines:
        m = FAILED.match(line)
        if m:
            cur = {"title": re.sub(r"\s{2,}", "  ", m.group(1)), "msg": [], "at": None, "arrow": None,
                   "frames": []}
            blocks.append(cur)
            continue
        if cur is None or RULE.match(line) or SUMMARY.match(line) or not line.strip():
            continue
        if AT.match(line):
            cur["at"] = line.strip()
        elif ARROW.match(line):
            cur["arrow"] = re.sub(r"^➜\s*(\d+)▕\s*", r"-> \1: ", line.strip())
        elif SNIPPET.match(line):
            continue
        elif FRAME.match(line) or re.match(r"^\s*\+\d+ vendor frames", line):
            loc = FRAME.match(line)
            if (loc and not loc.group(1).replace("\\", "/").startswith("vendor/")
                    and loc.group(1) not in (cur["at"] or "") and len(cur["frames"]) < MAX_FRAMES):
                cur["frames"].append(loc.group(1))
        elif cur["at"] is None:
            cur["msg"].append(line.strip())
    if not blocks:
        return None
    out = []
    for b in blocks[:MAX_FAILURES]:
        out.append(f"FAILED {b['title']}")
        msg = b["msg"][:MAX_MSG] + ([f"... (+{len(b['msg']) - MAX_MSG} lines)"] if len(b["msg"]) > MAX_MSG else [])
        out += ["  " + m for m in msg]
        if b["at"]:
            out.append("  " + b["at"] + (f"   {b['arrow']}" if b["arrow"] else ""))
        if b["frames"]:
            out.append("  frames: " + ", ".join(b["frames"]))
    if len(blocks) > MAX_FAILURES:
        out.append(f"... +{len(blocks) - MAX_FAILURES} more failures")
    out += [l.strip() for l in lines if SUMMARY.match(l)]
    return "\n".join(out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    text = sys.stdin.buffer.read().decode("utf-8", "replace")
    print(digest(text) or "\n".join(text.splitlines()[-30:]))
