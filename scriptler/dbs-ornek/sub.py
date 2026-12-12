"""Apply several exact-text replacements in one call; writes nothing unless every block matches.
Usage (stdin, quoted heredoc):
  python scripts/sub.py <<'EOF'
  @@@ resources/css/app.css
  <<<OLD
  old text (exact, must occur once; use "@@@ path all" to replace every occurrence)
  <<<NEW
  new text
  <<<END
  EOF
Multiple @@@ blocks (same or different files) are applied in order. Keeps each file's line endings."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdin.reconfigure(encoding="utf-8")
blocks, path, mode, buf, cur = [], None, None, [], {}
for line in sys.stdin.read().replace("\r\n", "\n").split("\n"):
    if line.startswith("@@@ ") and mode is None:
        parts = line[4:].strip().rsplit(" ", 1)
        every = len(parts) == 2 and parts[1] == "all"
        path = parts[0] if every else line[4:].strip()
        cur = {"path": path, "all": every}
    elif line == "<<<OLD" and path:
        mode, buf = "old", []
    elif line == "<<<NEW" and mode == "old":
        cur["old"], mode, buf = "\n".join(buf), "new", []
    elif line == "<<<END" and mode == "new":
        cur["new"], mode = "\n".join(buf), None
        blocks.append(dict(cur))
    elif mode:
        buf.append(line)
if mode or not blocks:
    sys.exit("parse error: each block needs @@@ path, <<<OLD, <<<NEW, <<<END")

files, errors = {}, []
for n, b in enumerate(blocks, 1):
    p = os.path.join(ROOT, b["path"])
    if p not in files:
        if not os.path.isfile(p):
            errors.append(f"#{n} {b['path']}: file not found")
            continue
        with open(p, encoding="utf-8", newline="") as f:
            files[p] = f.read()
    s = files[p]
    eol = "\r\n" if "\r\n" in s else "\n"
    old, new = b["old"].replace("\n", eol), b["new"].replace("\n", eol)
    count = s.count(old) if old else 0
    if count == 0 or (count > 1 and not b["all"]):
        errors.append(f"#{n} {b['path']}: old text found {count} times" + (" (add 'all')" if count > 1 else ""))
        continue
    files[p] = s.replace(old, new)
if errors:
    sys.exit("nothing written:\n" + "\n".join(errors))
for p, s in files.items():
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)
print(f"ok: {len(blocks)} replacement(s) in {len(files)} file(s)")
