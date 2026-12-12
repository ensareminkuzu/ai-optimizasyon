"""UserPromptSubmit kancasi: yeni prompt gelince oturumun baglam boyutunu ve
cache durumunu olcer; yeni oturuma gecmenin kazandirdigi cagri esigini
modele kisa bir not olarak verir. Karari model verir (AGENTS.md "Oturum Karari").

Not yalniz baglam AGENT_CONTEXT_WARN (varsayilan 110000) token'i astiginda eklenir
(~80 token). Cache sogumussa (son yanittan >= 60 dk) kullaniciya da bilgi gosterir.

Maliyet modeli (birim: input 1, cache read 0.1, 1h cache write 2, output 5;
2026-12-12 olcumu): yeni oturum acilisi + devir notu ~= SWITCH birim, yeni
oturumun calisma baglami ~= BASE_NEW token.
Sicak cache: kalmak N * 0.1 * ctx, gecis SWITCH + N * 0.1 * BASE_NEW
  -> esik N = SWITCH / (0.1 * (ctx - BASE_NEW)).
Soguk cache (>= COLD_MIN dk): kalmanin ilk cagrisi baglami 1h yazimla yeniden yazar (~2 * ctx)
  -> esik N = (SWITCH - 1.9 * ctx) / (0.1 * (ctx - BASE_NEW)), en az 1; ctx > ~45k'da hep 1.
"""
import json
import math
import os
import sys
from datetime import datetime, timezone

SWITCH = 85_000
BASE_NEW = 90_000
COLD_MIN = 60


def last_state(path):
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        fh.seek(max(0, size - 600_000))
        lines = fh.read().decode("utf-8", "ignore").splitlines()
    compacted = False
    for line in reversed(lines):
        if '"isCompactSummary":true' in line or '"compact_boundary"' in line:
            compacted = True
            continue
        if '"usage"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        usage = (row.get("message") or {}).get("usage")
        if row.get("type") == "assistant" and usage:
            ctx = (usage.get("input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
                   + usage.get("cache_creation_input_tokens", 0))
            return ctx, row.get("timestamp", ""), compacted
    return 0, "", compacted


def threshold(ctx, cold):
    extra = 1.9 * ctx if cold else 0
    return max(1, math.ceil((SWITCH - extra) / (0.1 * (ctx - BASE_NEW))))


def idle_minutes(stamp):
    try:
        then = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return 0
    return int((datetime.now(timezone.utc) - then).total_seconds() // 60)


def main():
    try:
        data = json.load(sys.stdin)
        path = data.get("transcript_path")
        if not path or not os.path.isfile(path):
            return
        ctx, stamp, compacted = last_state(path)
        if compacted or ctx < int(os.environ.get("AGENT_CONTEXT_WARN", "110000")):
            return
        idle = idle_minutes(stamp)
        cold = idle >= COLD_MIN
        limit = threshold(ctx, cold)
        out = {}
        if cold:
            note = (f"[context] ~{ctx // 1000}k tokens, cache is cold ({idle} min): the first call rewrites the "
                    f"context (~{2 * ctx // 1000}k units > switch ~{SWITCH // 1000}k). If this is a new task, a new "
                    f"session is almost always cheaper (threshold {limit} calls): apply AGENTS.md 'Session Decision'. "
                    "Ignore this note if the prompt continues the current task.")
            out["systemMessage"] = (
                f"This session was idle for {idle} minutes; its ~{ctx // 1000}k-token context will be rewritten "
                f"(~{2 * ctx // 1000}k units). Starting a new task in a new session costs ~65k units.")
        else:
            note = (f"[context] ~{ctx // 1000}k tokens, cache warm. If this prompt is a new task estimated at "
                    f"{limit}+ calls, a new session is cheaper: "
                    "apply AGENTS.md 'Session Decision'. Ignore this note if the prompt continues the current task.")
        out["hookSpecificOutput"] = {"hookEventName": "UserPromptSubmit", "additionalContext": note}
        print(json.dumps(out, ensure_ascii=False))
    except Exception:
        pass


if __name__ == "__main__":
    main()
