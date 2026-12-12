"""UserPromptSubmit kancasi: yeni prompt gelince oturumun baglam boyutunu ve
cache durumunu olcer; yeni oturuma gecmenin kazandirdigi cagri esigini
modele kisa bir not olarak verir. Karari model verir (AGENTS.md "Oturum Karari").

Not yalniz baglam DBS_CONTEXT_WARN (varsayilan 110000) token'i astiginda eklenir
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
        if compacted or ctx < int(os.environ.get("DBS_CONTEXT_WARN", "110000")):
            return
        idle = idle_minutes(stamp)
        cold = idle >= COLD_MIN
        limit = threshold(ctx, cold)
        out = {}
        if cold:
            note = (f"[baglam] ~{ctx // 1000}k token, cache sogudu ({idle} dk): ilk cagri baglami yeniden "
                    f"yazar (~{2 * ctx // 1000}k birim > gecis ~{SWITCH // 1000}k). Yeni is ise yeni oturum "
                    f"neredeyse her zaman daha ucuz (esik {limit} cagri): AGENTS.md 'Oturum Karari'nu uygula. "
                    "Suren isin parcasiysa bu notu yok say.")
            out["systemMessage"] = (
                f"Bu oturum {idle} dakikadir bekliyordu; ~{ctx // 1000}k token'lik baglam yeniden yazilacak "
                f"(~{2 * ctx // 1000}k birim). Uzun aradan sonra yeni ise yeni oturumda baslamak ~65k birim.")
        else:
            note = (f"[baglam] ~{ctx // 1000}k token, cache sicak. Bu prompt yeni bir is ise ve tahmini "
                    f"{limit}+ cagri surecekse yeni oturum daha ucuz: "
                    "AGENTS.md 'Oturum Karari'nu uygula. Suren isin parcasiysa bu notu yok say.")
        out["hookSpecificOutput"] = {"hookEventName": "UserPromptSubmit", "additionalContext": note}
        print(json.dumps(out, ensure_ascii=False))
    except Exception:
        pass


if __name__ == "__main__":
    main()
