"""Per-prompt token cost report for a Claude Code session.

Reads the session transcript (real API usage counters, not estimates) and writes:
  reports/<session>.md   prompt-by-prompt report: step summary + every API call with its tools
  reports/<session>.csv  one row per API call / tool share, for later analysis
  reports/index.csv      one row per prompt across all sessions

Usage: python token_report.py <transcript.jsonl>   or, as a Stop hook, hook JSON on stdin.
Standard library only.
"""

import csv
import json
import os
import re
import sys
from collections import OrderedDict, defaultdict
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "reports")

# Relative price weights (input = 1). Anthropic pricing structure: cache read 0.1x,
# 5-minute cache write 1.25x, 1-hour cache write 2x, output 5x. Output includes thinking.
W_IN, W_READ, W_W5, W_W1H, W_OUT = 1.0, 0.1, 1.25, 2.0, 5.0

STEP_ORDER = [
    "Anlama + plan",
    "Okuma / arama",
    "Kod yazma / düzenleme",
    "Test / derleme",
    "Tarayıcı",
    "Alt ajan",
    "Görev listesi / kapanış",
    "Dosya gönderme",
    "Diğer araç",
    "Cevap yazma",
    "Bağlam sıkıştırma",
]


def load(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def usage_parts(usage):
    cc = usage.get("cache_creation") or {}
    w1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
    w5 = cc.get("ephemeral_5m_input_tokens", 0) or 0
    total_write = usage.get("cache_creation_input_tokens", 0) or 0
    if w1h + w5 != total_write:
        w5 = max(0, total_write - w1h)
    return {
        "input": usage.get("input_tokens", 0) or 0,
        "cache_read": usage.get("cache_read_input_tokens", 0) or 0,
        "cache_write_5m": w5,
        "cache_write_1h": w1h,
        "output": usage.get("output_tokens", 0) or 0,
        "thinking": (usage.get("output_tokens_details") or {}).get("thinking_tokens", 0) or 0,
    }


def units(u):
    return u["input"] * W_IN + u["cache_read"] * W_READ + u["cache_write_5m"] * W_W5 + u["cache_write_1h"] * W_W1H + u["output"] * W_OUT


def is_human_prompt(row):
    if row.get("type") != "user" or row.get("isMeta") or row.get("isCompactSummary"):
        return False
    content = row.get("message", {}).get("content")
    if isinstance(content, str):
        return (row.get("origin") or {}).get("kind") == "human" or row.get("promptSource") is not None
    if isinstance(content, list):
        kinds = {part.get("type") for part in content if isinstance(part, dict)}
        return "tool_result" not in kinds and ((row.get("origin") or {}).get("kind") == "human" or row.get("promptSource") is not None)
    return False


def prompt_text(row):
    content = row["message"]["content"]
    if isinstance(content, list):
        text = " ".join(part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text")
        if any(isinstance(part, dict) and part.get("type") == "image" for part in content):
            text = "[görsel] " + text
    else:
        text = content
    text = re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.S)
    return re.sub(r"\s+", " ", text).strip()


# Session-decision line required by AGENTS.md: "Session decision: ~N calls, threshold M -> continue (...)"
# (Turkish form "Oturum karari: ~N cagri, esik M -> devam" also matches).
DECISION = re.compile(
    r"(?:oturum karar[iı]|session decision)\s*:\s*~?\s*(\d+)(?:\s*[-–]\s*(\d+))?\s*(?:[cç]a[gğ]r[iı]|calls?)"
    r"(?:[^\n]*?(?:e[sş]i[kğ]|threshold)\s*(?:~\s*)?(\d+|yok|none|-))?(?:[^\n]*?->\s*([^\n(.;]+))?",
    re.I)


def decision_of(turn):
    """First decision line written in the turn's assistant text: (estimate, threshold, verdict) or None."""
    for call in turn["calls"]:
        for text in call.get("texts", []):
            m = DECISION.search(text)
            if m:
                low, high = int(m.group(1)), int(m.group(2) or m.group(1))
                return (low + high) / 2, m.group(3) or "", (m.group(4) or "").strip()
    return None


def bash_step(command):
    c = command.lower()
    if re.search(r"artisan test|phpunit|pytest|npm test|npm run (build|test)|jest|vitest|cargo (test|build)|go test|dotnet (test|build)|mvn|gradle", c):
        return "Test / derleme"
    if re.search(r"python[^\n]*-(i|c)?\s*-?\s*<<|sed -i|cat >|> [^&]|write|\.replace\(|rm |mkdir|cp |git rm", c):
        return "Kod yazma / düzenleme"
    return "Okuma / arama"


def tool_step(name, tool_input):
    if name in ("Read", "Grep", "Glob"):
        return "Okuma / arama"
    if name in ("Edit", "Write", "NotebookEdit"):
        return "Kod yazma / düzenleme"
    if name in ("Bash", "PowerShell"):
        return bash_step(tool_input.get("command", ""))
    if name.startswith("mcp__Claude_Browser__") or name.startswith("mcp__claude-in-chrome__"):
        return "Tarayıcı"
    if name == "Agent":
        return "Alt ajan"
    if name.startswith("mcp__ccd_turn__"):
        return "Görev listesi / kapanış"
    if name == "SendUserFile":
        return "Dosya gönderme"
    return "Diğer araç"


def tool_detail(name, tool_input):
    if name in ("Bash", "PowerShell"):
        return tool_input.get("description") or tool_input.get("command", "")[:60]
    if name in ("Read", "Edit", "Write"):
        return os.path.basename(tool_input.get("file_path", ""))
    if name in ("Grep", "Glob"):
        return tool_input.get("pattern", "")[:50]
    if name == "Agent":
        return f"{tool_input.get('subagent_type', 'general')}: {tool_input.get('description', '')}"
    if name.endswith("browser_batch"):
        actions = tool_input.get("actions") or []
        return f"{len(actions)} eylem: " + ", ".join(a.get("name", "") for a in actions[:6])
    if name.endswith("__computer"):
        return tool_input.get("action", "")
    if name.endswith("__navigate"):
        return tool_input.get("url", "")[:60]
    if name == "SendUserFile":
        return f"{len(tool_input.get('files') or [])} dosya"
    if name.endswith("update_plan"):
        return "plan" if "items" in tool_input else "ilerlet"
    return ""


def short_name(name):
    return name.replace("mcp__Claude_Browser__", "Browser.").replace("mcp__ccd_turn__", "Turn.").replace("mcp__", "")


def result_chars(content):
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        total = 0
        for part in content:
            if isinstance(part, dict):
                if part.get("type") == "text":
                    total += len(part.get("text", ""))
                elif part.get("type") == "image":
                    total += 0
        return total
    return 0


def parse_session(path):
    rows = load(path)
    session_id = next((r.get("sessionId") for r in rows if r.get("sessionId")), os.path.splitext(os.path.basename(path))[0])
    session_dir = os.path.splitext(path)[0]

    calibration = {}
    for row in rows:
        if row.get("type") == "cost-state":
            calibration = row.get("modelUsage") or {}

    turns = []
    current = None
    calls = OrderedDict()
    tool_owner = {}
    results = {}
    images = defaultdict(int)

    for row in rows:
        if is_human_prompt(row):
            current = {"index": len(turns) + 1, "time": row.get("timestamp", ""), "prompt": prompt_text(row), "calls": []}
            turns.append(current)
            continue
        if row.get("type") == "user" and isinstance(row.get("message", {}).get("content"), list):
            for part in row["message"]["content"]:
                if isinstance(part, dict) and part.get("type") == "tool_result":
                    tid = part.get("tool_use_id")
                    results[tid] = results.get(tid, 0) + result_chars(part.get("content"))
                    if isinstance(part.get("content"), list):
                        images[tid] += sum(1 for p in part["content"] if isinstance(p, dict) and p.get("type") == "image")
            continue
        if row.get("type") != "assistant" or current is None:
            continue
        message = row.get("message") or {}
        mid = message.get("id")
        if not mid:
            continue
        if mid not in calls:
            call = {
                "id": mid,
                "time": row.get("timestamp", ""),
                "model": message.get("model", ""),
                "usage": usage_parts(message.get("usage") or {}),
                "tools": [],
                "text_chars": 0,
                "texts": [],
                "turn": current,
            }
            calls[mid] = call
            current["calls"].append(call)
        call = calls[mid]
        for part in message.get("content") or []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                tool = {"id": part.get("id"), "name": part.get("name", ""), "input": part.get("input") or {}}
                call["tools"].append(tool)
                tool_owner[tool["id"]] = tool
            elif part.get("type") == "text":
                call["text_chars"] += len(part.get("text", ""))
                call["texts"].append(part.get("text", ""))

    for tid, tool in tool_owner.items():
        tool["result_chars"] = results.get(tid, 0)
        tool["images"] = images.get(tid, 0)

    # Sub-agents: their own transcripts, linked to the Agent tool call.
    sub_dir = os.path.join(session_dir, "subagents")
    if os.path.isdir(sub_dir):
        for name in os.listdir(sub_dir):
            if not name.endswith(".meta.json"):
                continue
            try:
                meta = json.load(open(os.path.join(sub_dir, name), encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            log = os.path.join(sub_dir, name.replace(".meta.json", ".jsonl"))
            if not os.path.isfile(log):
                continue
            seen = {}
            for row in load(log):
                msg = row.get("message") or {}
                if row.get("type") == "assistant" and msg.get("id"):
                    seen[msg["id"]] = (msg.get("model", meta.get("model", "")), usage_parts(msg.get("usage") or {}))
            tool = tool_owner.get(meta.get("toolUseId"))
            if tool is not None:
                tool["subagent"] = {"type": meta.get("agentType", ""), "model": meta.get("model", ""), "calls": list(seen.values())}

    # Context compaction calls, assigned to the prompt that was running at that time.
    record = os.path.join(sub_dir, "model-calls", "calls.jsonl.record")
    if os.path.isfile(record):
        for row in load(record):
            came = (row.get("attachment") or {}).get("came")
            if not isinstance(came, dict) or not came.get("usage"):
                continue
            owner = None
            for turn in turns:
                if turn["time"] <= row.get("timestamp", ""):
                    owner = turn
            if owner is not None:
                owner["calls"].append({"id": came.get("requestId", "compact"), "time": row.get("timestamp", ""), "model": "", "usage": usage_parts(came["usage"]), "tools": [], "text_chars": 0, "compact": True, "turn": owner})
                owner["calls"].sort(key=lambda c: c["time"])

    return session_id, turns, calibration


def usd_rate(calibration, model, totals_by_model):
    data = calibration.get(model)
    if not data or not data.get("costUSD"):
        return None
    total_units = (
        data.get("inputTokens", 0) * W_IN + data.get("cacheReadInputTokens", 0) * W_READ
        + data.get("cacheCreationEphemeral5mInputTokens", 0) * W_W5 + data.get("cacheCreationEphemeral1hInputTokens", 0) * W_W1H
        + data.get("outputTokens", 0) * W_OUT
    )
    return data["costUSD"] / total_units if total_units else None


def split_call(call, turn_first):
    """Splits one API call into step shares. Output belongs to the tool calls it wrote; the call's
    input side (reading the whole context again) is shared the same way."""
    if call.get("compact"):
        return [("Bağlam sıkıştırma", "compact", "", 1.0)]
    tools = call["tools"]
    if not tools:
        return [("Cevap yazma" if call["text_chars"] else "Anlama + plan", "metin", "", 1.0)]
    share = 1.0 / len(tools)
    parts = []
    for tool in tools:
        step = tool_step(tool["name"], tool["input"])
        if turn_first and step == "Görev listesi / kapanış":
            step = "Anlama + plan"
        parts.append((step, short_name(tool["name"]), tool_detail(tool["name"], tool["input"]), share))
    return parts


def fmt(n):
    return f"{int(round(n)):,}".replace(",", ".")


def money(x):
    return "—" if x is None else f"${x:,.3f}"


def write_reports(session_id, turns, calibration):
    os.makedirs(OUT, exist_ok=True)
    rates = {model: usd_rate(calibration, model, None) for model in calibration}
    md = [f"# Token maliyet raporu — oturum `{session_id[:8]}`", ""]
    md += [
        "Kaynak: oturum kaydındaki gerçek API sayaçları. Birim = girdi token eşdeğeri (önbellek okuma ×0,1, 5 dk önbellek yazma ×1,25, 1 sa önbellek yazma ×2, çıktı ×5).",
        "USD: oturumun `cost-state` toplamına göre ölçeklenmiş tahmin. Çıktı token'ına düşünme (thinking) dahildir; ayrıca gösterilir.",
        "Çeviri: model Türkçe istemi doğrudan işler, ayrı bir çeviri adımı yoktur; bu yüzden ayrı satır olarak ölçülemez. Türkçenin etkisi metin uzunluğu/token sayısında görülür.",
        "Bir çağrıda birden fazla araç varsa çağrının maliyeti araçlar arasında eşit bölünür. 'Araç sonucu' sütunu, aracın döndürdüğü ve sonraki çağrılarda bağlama giren metnin karakter sayısıdır.",
        "",
    ]
    csv_rows = []
    index_rows = []

    def row_usd(model, u):
        rate = rates.get(model)
        return units(u) * rate if rate else None

    md_turns = []
    for turn in turns:
        if not turn["calls"]:
            continue
        steps = OrderedDict((s, defaultdict(float)) for s in STEP_ORDER)
        lines = []
        tot = defaultdict(float)
        tot_usd = 0.0
        for n, call in enumerate(turn["calls"], 1):
            u = call["usage"]
            usd = row_usd(call["model"] or "claude-opus-5-5", u)
            for key, value in u.items():
                tot[key] += value
            tot["units"] += units(u)
            tot_usd += usd or 0
            parts = split_call(call, n == 1)
            tools_txt = "<br>".join(f"{name}{(' — ' + detail) if detail else ''}" for _, name, detail, _ in parts)
            res = sum(t.get("result_chars", 0) for t in call["tools"])
            imgs = sum(t.get("images", 0) for t in call["tools"])
            step_txt = " / ".join(OrderedDict.fromkeys(p[0] for p in parts))
            lines.append(
                f"| {n} | {call['time'][11:19]} | {step_txt} | {tools_txt} | {fmt(u['input'])} | {fmt(u['cache_read'])} | {fmt(u['cache_write_5m'] + u['cache_write_1h'])} | {fmt(u['output'])} | {fmt(u['thinking'])} | {fmt(units(u))} | {money(usd)} | {fmt(res)}{f' +{imgs} görsel' if imgs else ''} |"
            )
            for step, name, detail, share in parts:
                bucket = steps[step]
                bucket["calls"] += share
                for key, value in u.items():
                    bucket[key] += value * share
                bucket["units"] += units(u) * share
                bucket["usd"] += (usd or 0) * share
                csv_rows.append([session_id, turn["index"], turn["time"], n, call["time"], step, name, detail, round(share, 3), *(round(u[k] * share) for k in ("input", "cache_read", "cache_write_5m", "cache_write_1h", "output", "thinking")), round(units(u) * share), round((usd or 0) * share, 5)])
            for tool in call["tools"]:
                sub = tool.get("subagent")
                if not sub:
                    continue
                sub_tot = defaultdict(float)
                for model, su in sub["calls"]:
                    for key, value in su.items():
                        sub_tot[key] += value
                    sub_tot["units"] += units(su)
                    sub_tot["usd"] += row_usd(model or sub["model"], su) or 0
                lines.append(f"| ↳ | | Alt ajan ({sub['type']}, {sub['model']}) | {len(sub['calls'])} çağrı | {fmt(sub_tot['input'])} | {fmt(sub_tot['cache_read'])} | {fmt(sub_tot['cache_write_5m'] + sub_tot['cache_write_1h'])} | {fmt(sub_tot['output'])} | {fmt(sub_tot['thinking'])} | {fmt(sub_tot['units'])} | {money(sub_tot['usd'])} | |")
                bucket = steps["Alt ajan"]
                for key in ("input", "cache_read", "cache_write_5m", "cache_write_1h", "output", "thinking", "units", "usd"):
                    bucket[key] += sub_tot[key]
                    tot[key if key != "usd" else "sub_usd"] += sub_tot[key]
                tot_usd += sub_tot["usd"]

        tool_count = sum(len(c["tools"]) for c in turn["calls"])
        excerpt = turn["prompt"][:160] + ("…" if len(turn["prompt"]) > 160 else "")
        block = [f"## Prompt {turn['index']} — {turn['time'][:16].replace('T', ' ')}", "", f"> {excerpt or '(boş)'}", ""]
        block.append(f"**Toplam:** {len(turn['calls'])} API çağrısı, {tool_count} araç çağrısı, {fmt(tot['units'])} birim, {money(tot_usd)}. "
                     f"Önbellek okuma payı: %{(tot['cache_read'] * W_READ / tot['units'] * 100) if tot['units'] else 0:.0f}. "
                     f"Çıktı: {fmt(tot['output'])} token (düşünme {fmt(tot['thinking'])}).")
        block += ["", "### Adım özeti", "", "| Adım | Çağrı payı | Girdi | Önbellek okuma | Önbellek yazma | Çıktı | Düşünme | Birim | Pay | USD |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for step, b in steps.items():
            if not b:
                continue
            pct = b["units"] / tot["units"] * 100 if tot["units"] else 0
            block.append(f"| {step} | {b['calls']:.1f} | {fmt(b['input'])} | {fmt(b['cache_read'])} | {fmt(b['cache_write_5m'] + b['cache_write_1h'])} | {fmt(b['output'])} | {fmt(b['thinking'])} | {fmt(b['units'])} | %{pct:.0f} | {money(b['usd'])} |")
        block += ["", "<details><summary>Çağrı çağrı ayrıntı</summary>", "", "| # | Saat | Adım | Araçlar | Girdi | Önb. okuma | Önb. yazma | Çıktı | Düşünme | Birim | USD | Araç sonucu (karakter) |", "|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|", *lines, "", "</details>", ""]
        md_turns.append(block)
        index_rows.append([session_id, turn["index"], turn["time"], excerpt.replace("\n", " "), len(turn["calls"]), tool_count, round(tot["input"]), round(tot["cache_read"]), round(tot["cache_write_5m"] + tot["cache_write_1h"]), round(tot["output"]), round(tot["thinking"]), round(tot["units"]), round(tot_usd, 4)])

    md += ["## Prompt listesi", "", "| # | Zaman | Prompt | API çağrısı | Araç | Birim | USD |", "|---:|---|---|---:|---:|---:|---:|"]
    for r in index_rows:
        md.append(f"| {r[1]} | {r[2][:16].replace('T', ' ')} | {r[3][:70]} | {r[4]} | {r[5]} | {fmt(r[11])} | {money(r[12])} |")
    md.append("")
    calib = calibration_rows(session_id, turns)
    if calib:
        md += ["## Tahmin vs gercek (Oturum karari satiri)", "", "Gercek = o prompttaki API cagrisi (sikistirma haric). Sapma = gercek / tahmin.", "",
               "| # | Tahmin | Esik | Karar | Gercek API | Arac | Sapma |", "|---:|---:|---:|---|---:|---:|---:|"]
        for r in calib:
            md.append(f"| {r[1]} | {r[2]:g} | {r[3] or '—'} | {r[4] or '—'} | {r[5]} | {r[6]} | {r[7]:.2f}x |")
        md.append("")
        write_calibration(session_id, calib)
    for block in md_turns:
        md += block

    base = os.path.join(OUT, session_id)
    with open(base + ".md", "w", encoding="utf-8") as handle:
        handle.write("\n".join(md))
    header = ["session", "prompt", "prompt_time", "call", "call_time", "step", "tool", "detail", "share", "input", "cache_read", "cache_write_5m", "cache_write_1h", "output", "thinking", "units", "usd"]
    with open(base + ".csv", "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(header)
        writer.writerows(csv_rows)

    index_path = os.path.join(OUT, "index.csv")
    existing = []
    if os.path.isfile(index_path):
        with open(index_path, encoding="utf-8-sig", newline="") as handle:
            existing = [r for r in csv.reader(handle, delimiter=";")][1:]
    existing = [r for r in existing if r and r[0] != session_id] + [[str(x) for x in r] for r in index_rows]
    with open(index_path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(["session", "prompt", "time", "excerpt", "api_calls", "tool_calls", "input", "cache_read", "cache_write", "output", "thinking", "units", "usd"])
        writer.writerows(existing)
    return base + ".md"


def calibration_rows(session_id, turns):
    rows = []
    for turn in turns:
        found = decision_of(turn)
        if not found:
            continue
        est, limit, verdict = found
        api = sum(1 for c in turn["calls"] if not c.get("compact"))
        tools = sum(len(c["tools"]) for c in turn["calls"])
        rows.append([session_id, turn["index"], est, limit, verdict[:40], api, tools, api / est if est else 0.0])
    return rows


def write_calibration(session_id, rows):
    path = os.path.join(OUT, "calibration.csv")
    existing = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8-sig", newline="") as handle:
            existing = [r for r in csv.reader(handle, delimiter=";")][1:]
    existing = [r for r in existing if r and r[0] != session_id] + [[str(x) if not isinstance(x, float) else f"{x:.2f}" for x in r] for r in rows]
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(["session", "prompt", "estimate", "threshold", "verdict", "actual_api_calls", "tool_calls", "ratio"])
        writer.writerows(existing)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    if path is None:
        try:
            payload = json.load(sys.stdin)
            path = payload.get("transcript_path")
        except (json.JSONDecodeError, ValueError):
            path = None
    if not path or not os.path.isfile(path):
        return 0
    try:
        session_id, turns, calibration = parse_session(path)
        report = write_reports(session_id, turns, calibration)
        if len(sys.argv) > 1:
            print(report)
            for r in calibration_rows(session_id, turns):
                print(f"prompt {r[1]}: tahmin ~{r[2]:g}, esik {r[3] or '-'}, karar {r[4] or '-'} -> gercek {r[5]} API cagrisi ({r[7]:.2f}x)")
    except Exception as error:  # a reporting failure must never block the session
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, "errors.log"), "a", encoding="utf-8") as handle:
            handle.write(f"{datetime.now(timezone.utc).isoformat()} {path}: {error!r}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
