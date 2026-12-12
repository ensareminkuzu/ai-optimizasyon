"""PostToolUse kancasi: buyuk arac sonuclarini yonetir (token tahmini = karakter/4).

- Bash sonucu > DBS_OUTPUT_TRIM (varsayilan 4000) token ise: tam cikti
  .claude/token-usage/outputs/ altina yazilir, modele bas + son satirlar ve dosya yolu
  gider (updatedToolOutput). Dosya yazilamazsa kisaltma yapilmaz (bilgi kaybolmaz).
  Kisaltmayi atlamak icin komuta `# full-output` yorumu eklenir; outputs/ dosyasini
  okuyan komutlar da kisaltilmaz.
- Diger araclarda sonuc > DBS_OUTPUT_WARN (varsayilan 4000) token ise ~50 tokenlik not.
Hata olursa sessizce cikar; oturumu asla engellemez.
"""
import json
import os
import sys
import time
from pathlib import Path

# Tools whose tool_response is not what the model sees (e.g. Edit returns the whole
# original file, but the model only gets "file updated").
SKIP_TOOLS = {"Edit", "MultiEdit", "Write", "NotebookEdit", "TodoWrite"}
SKIP_KEYS = {"originalFile", "oldString", "newString", "structuredPatch", "filePath", "base64", "data"}
OUT_DIR = Path(os.environ.get("DBS_OUTPUT_DIR") or Path(__file__).resolve().parent / "outputs")
KEEP_FILES = 20
OWN_FILES = "[0-9]" * 8 + "-" + "[0-9]" * 6 + "-*.txt"  # only files save_full() wrote: YYYYMMDD-HHMMSS-<id>.txt
HEAD_LINES, HEAD_CHARS = 40, 3000
TAIL_LINES, TAIL_CHARS = 80, 6000


def visible_chars(value):
    """Sums string lengths in a tool_response, skipping metadata/echo keys."""
    if isinstance(value, str):
        return len(value)
    if isinstance(value, list):
        return sum(visible_chars(v) for v in value)
    if isinstance(value, dict):
        if value.get("type") == "image":
            return 0
        return sum(visible_chars(v) for k, v in value.items() if k not in SKIP_KEYS)
    return 0


def shorten(text):
    """Head + tail of text; tail is longer because test summaries and errors end there."""
    lines = text.splitlines()
    head = "\n".join(lines[:HEAD_LINES])[:HEAD_CHARS]
    tail = "\n".join(lines[-TAIL_LINES:])[-TAIL_CHARS:]
    return head, tail, len(lines)


def save_full(data, resp):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    name = time.strftime("%Y%m%d-%H%M%S") + "-" + (data.get("tool_use_id") or "x")[-8:] + ".txt"
    path = OUT_DIR / name
    cmd = (data.get("tool_input") or {}).get("command", "")
    path.write_text(f"$ {cmd}\n--- stdout ---\n{resp.get('stdout') or ''}\n--- stderr ---\n{resp.get('stderr') or ''}\n",
                    encoding="utf-8", newline="\n")
    for old in sorted(OUT_DIR.glob(OWN_FILES))[:-KEEP_FILES]:
        old.unlink(missing_ok=True)
    return path


def trim_bash(data, tokens):
    resp = data.get("tool_response")
    cmd = (data.get("tool_input") or {}).get("command", "")
    if not isinstance(resp, dict) or resp.get("isImage") or "full-output" in cmd or "token-usage/outputs" in cmd:
        return None
    try:
        path = save_full(data, resp)
    except Exception:
        return None
    try:
        shown = path.relative_to(Path(data.get("cwd") or os.getcwd())).as_posix()
    except ValueError:
        shown = path.as_posix()
    new = dict(resp)
    for key in ("stdout", "stderr"):
        text = resp.get(key) or ""
        if len(text) // 4 <= 500:
            continue
        head, tail, n = shorten(text)
        new[key] = (f"{head}\n\n[... {key} kisaltildi: {n} satir, ~{len(text) // 4000}k token. Tamami: {shown} "
                    f"(rg -n ile ara; tam cikti gerekirse komuta # full-output ekle) ...]\n\n{tail}")
    note = f"[cikti] Bash ~{tokens // 1000}k token dondu, bas/son kismi gosterildi; tamami {shown}."
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note, "updatedToolOutput": new}}


def main():
    try:
        data = json.load(sys.stdin)
        tool = data.get("tool_name", "")
        if tool in SKIP_TOOLS:
            return
        tokens = visible_chars(data.get("tool_response")) // 4
        if tool == "Bash" and tokens > int(os.environ.get("DBS_OUTPUT_TRIM", "4000")):
            out = trim_bash(data, tokens)
            if out:
                print(json.dumps(out, ensure_ascii=False))
                return
        if tokens <= int(os.environ.get("DBS_OUTPUT_WARN", "4000")):
            return
        short = tool.replace("mcp__Claude_Browser__", "Browser.").replace("mcp__", "")
        note = (f"[cikti] {short} ~{tokens // 1000}k token dondu; her sonraki cagrida yeniden okunur. "
                "Sonrakilerde kis: tail/head, rg -n + satir araligi, ozet; genis okuma -> Explore alt ajani.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}},
                         ensure_ascii=False))
    except Exception:
        pass


if __name__ == "__main__":
    main()
