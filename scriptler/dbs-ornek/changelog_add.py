"""Insert a CHANGELOG.md entry at the top (below the template block) in one call.
Usage: composer changelog-add -- "Kisa baslik" --files "`a`, `b`" --what "..." --why "..." --test "..." [--risk "..."] [--date YYYY-MM-DD]
Keeps the file's line endings; refuses non-ASCII text (CHANGELOG is ASCII-only Turkish)."""
import argparse
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "CHANGELOG.md")
FIELDS = [("files", "Degisen dosyalar"), ("what", "Ne degisti"), ("why", "Neden"), ("test", "Test/komut"), ("risk", "Notlar/Risk")]

ap = argparse.ArgumentParser()
ap.add_argument("title")
ap.add_argument("--date", default=date.today().isoformat())
for key, _ in FIELDS:
    ap.add_argument("--" + key, required=key != "risk", default="Yok.")
a = ap.parse_args()

lines = [f"### {a.date} - {a.title}"] + [f"- {label}: {getattr(a, key).strip()}" for key, label in FIELDS]
entry = "\n".join(lines) + "\n\n"
bad = sorted({c for c in entry if ord(c) > 127})
if bad:
    sys.exit("non-ASCII characters (CHANGELOG is ASCII-only): " + " ".join(bad))

with open(PATH, encoding="utf-8", newline="") as f:
    s = f.read()
eol = "\r\n" if "\r\n" in s else "\n"
fence = "```" + eol + eol  # end of the template block
i = s.find(fence)
if i < 0:
    sys.exit("template block end not found in CHANGELOG.md")
i += len(fence)
with open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(s[:i] + entry.replace("\n", eol) + s[i:])
print(f"added: ### {a.date} - {a.title}")
