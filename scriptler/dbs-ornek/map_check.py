"""Check PROJECT_MAP.md against the repo: every listed path exists and every
app/routes/views/tests/seeders/factories/config file belongs to a module block.
Usage: python scripts/map_check.py   (or: composer map-check). Exit 1 on problems."""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
CTRL = "app/Http/Controllers/"
VIEWS = "resources/views/"
AREAS = ["app/", "routes/", "resources/views/", "tests/", "database/seeders/", "database/factories/", "config/"]
SELECTOR_START = ("[", "#", "bind", "table[", "form[")

files = set(subprocess.run(["git", "ls-files", "-co", "--exclude-standard"],
                           capture_output=True, text=True, encoding="utf-8").stdout.splitlines())
dirs = set()
for f in files:
    while "/" in f:
        f = f.rsplit("/", 1)[0]
        dirs.add(f)
code = (open("resources/js/app.js", encoding="utf-8").read()
        + open("resources/css/app.css", encoding="utf-8").read())
lines = open("PROJECT_MAP.md", encoding="utf-8").read().splitlines()


def ignored(path):
    return subprocess.run(["git", "check-ignore", "-q", path]).returncode == 0


def resolve(tok, prev_dir):
    if tok.endswith("/*"):
        base = tok[:-2]
        for c in (base, CTRL + base, VIEWS + base, prev_dir and prev_dir + "/" + base):
            if c and c in dirs:
                return c + "/"
        return None
    if tok.endswith("-*"):
        base = tok[:-1]
        for c in (VIEWS + base, base):
            if any(f.startswith(c) for f in files):
                return c
        return None
    if tok.endswith("Controller"):
        cands = [CTRL + tok + ".php"]
    elif re.fullmatch(r"[A-Z]\w*Test", tok):
        cands = ["tests/Feature/" + tok + ".php", "tests/Unit/" + tok + ".php"]
    else:
        bases = ([prev_dir + "/" + tok] if prev_dir and "/" not in tok else []) + [tok, VIEWS + tok, CTRL + tok, "app/" + tok]
        cands = [b + e for b in bases for e in ("", ".php", ".blade.php")]
    for c in cands:
        if c in files or (c.endswith("/") and c.rstrip("/") in dirs):
            return c
    if tok.endswith("/") and tok.rstrip("/") in dirs:
        return tok
    return None


def looks_like_path(t):
    if any(ch in t for ch in " ?{=|") or t.startswith("/") or "->" in t or re.fullmatch(r"[A-Z_]+", t):
        return False
    return bool(t.startswith(".") or "/" in t or re.search(r"\.(php|json|md|mjs|py|jpeg|js|css)$", t)
                or re.fullmatch(r"[a-z][a-z0-9-]+|[A-Z]\w+", t))


problems, covered, section, has_files, in_files = [], [], None, False, False
for i, line in enumerate(lines):
    m = re.match(r"^## (\d+)\.", line)
    if m:
        section, in_files = int(m.group(1)), False
        continue
    if line.startswith("### "):
        block = []
        for nxt in lines[i + 1:]:
            if nxt.startswith("##"):
                break
            block.append(nxt)
        has_files, in_files = any(b.startswith("Files:") for b in block), False
        continue
    if section not in (4, 8):
        continue
    if line.startswith("Files:"):
        in_files = True
        continue
    if not line.startswith("- ") or (section == 8 and has_files and not in_files):
        continue
    parts, depth, prev_dir = line.split("`"), 0, None
    for idx, tok in enumerate(parts):
        if idx % 2 == 0:
            depth = max(depth + tok.count("(") - tok.count(")"), 0)
            continue
        if depth and "/" not in tok and not re.search(r"\.\w+$", tok):
            continue  # method name or test filter key in parentheses
        if tok.startswith(SELECTOR_START) or line[2:].startswith(("JS:", "CSS:")):
            key = tok.replace(" block", "")
            bare = key.lstrip("#")
            if key not in code and not (key.startswith("#") and f"'{bare}'" in code):
                problems.append(f"line {i + 1}: selector not found: {tok}")
            continue
        if not looks_like_path(tok):
            continue
        res = resolve(tok, prev_dir)
        if res is None:
            if not ignored(tok):
                problems.append(f"line {i + 1}: path not found: {tok}")
            continue
        covered.append(res)
        prev_dir = res.rstrip("/") if res.endswith("/") else res.rsplit("/", 1)[0]


def is_covered(f):
    for c in covered:
        if c.endswith("/") and f.startswith(c):
            return True
        if f == c or (not re.search(r"\.\w+$", c) and f.startswith(c)):
            return True
    return False


uncovered = sorted(f for f in files if f.startswith(tuple(AREAS)) and not is_covered(f) and not f.endswith(".gitkeep"))
problems += [f"not in any module block: {f}" for f in uncovered]
total = sum(1 for f in files if f.startswith(tuple(AREAS)))
print(f"PROJECT_MAP check: {len(covered)} paths resolved, {total - len(uncovered)}/{total} files covered, {len(problems)} problems")
for p in problems:
    print("  " + p)
sys.exit(1 if problems else 0)
