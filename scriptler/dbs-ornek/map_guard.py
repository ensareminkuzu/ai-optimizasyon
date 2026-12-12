"""PostToolUse kancasi (Edit|Write): PROJECT_MAP.md veya haritanin kapsadigi alanlarda
(app/ routes/ resources/views/ tests/ database/seeders/ database/factories/ config/)
bir dosya degisince scripts/map_check.py calisir.

- Sorun yoksa cikti yok. Sorun varsa ilk satirlar [harita] notu olarak modele gider
  (additionalContext); engellemez.
- Ayni oturumda ayni sorun listesi tekrar bildirilmez (durum: outputs/map_guard_state.json).
- Bash ile yazilan dosyalari gormez; onlar icin elle `composer map-check`.
Hata olursa sessizce cikar; oturumu asla engellemez.
"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AREAS = ("app/", "routes/", "resources/views/", "tests/", "database/seeders/", "database/factories/", "config/")
STATE = Path(__file__).resolve().parent / "outputs" / "map_guard_state.json"
MAX_PROBLEMS = 7


def in_scope(file_path):
    try:
        rel = Path(file_path).resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return False
    return rel == "PROJECT_MAP.md" or rel.startswith(AREAS)


def already_reported(session, digest):
    try:
        last = json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        last = {}
    try:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps({"session": session, "digest": digest}), encoding="utf-8")
    except Exception:
        pass
    return bool(digest) and last.get("session") == session and last.get("digest") == digest


def main():
    try:
        data = json.load(sys.stdin)
        path = (data.get("tool_input") or {}).get("file_path") or ""
        if not path or not in_scope(path):
            return
        run = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "map_check.py")], cwd=ROOT,
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        lines = [line.strip() for line in run.stdout.splitlines() if line.strip()]
        problems = lines[1:] if run.returncode == 1 else []
        digest = hashlib.sha1("\n".join(problems).encode("utf-8")).hexdigest() if problems else ""
        if already_reported(data.get("session_id", ""), digest) or not problems:
            return
        shown = problems[:MAX_PROBLEMS]
        more = f"\n  ... +{len(problems) - MAX_PROBLEMS} sorun daha (composer map-check)" if len(problems) > MAX_PROBLEMS else ""
        note = (f"[harita] {lines[0]}\n  " + "\n  ".join(shown) + more
                + "\nIlgili modul blogunu guncelle (PROJECT_MAP.md bolum 9); is yarim kaldiysa sonda duzelt.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}},
                         ensure_ascii=False))
    except Exception:
        pass


if __name__ == "__main__":
    main()
