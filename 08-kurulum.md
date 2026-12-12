# 08 - Kurulum Kontrol Listesi

## Yeni makine

1. Install: git, gh (`gh auth login`), Python 3 (on PATH as `python`), Claude Code.
2. Clone this guide: `gh repo clone ensareminkuzu/ai-optimizasyon "D:/Ensar Emin Kuzu/AI Optimizasyon"` (or set `AI_REHBER_DIR` if the path differs).
3. Register `rehber_guard.py` in `~/.claude/settings.json` (snippet in `04-otomasyon.md`); validate JSON.
4. Clone project repos; project hooks come with `.claude/settings.json`.
5. Recreate machine-local settings (`.claude/settings.local.json`): skill overrides (off / name-only), disabled connectors. Not in git by design.
6. Persistent memory is per machine: re-create key feedback memories (design approval rule, skill adoption rule) or import them.
7. Open a new session and check: hooks fire (e.g. a `[cikti]` note on a big command), `Oturum karari` line appears.

## Yeni proje

1. Copy `sablonlar/AGENTS.dbs-ornek.md` -> `AGENTS.md`; strip DBS specifics, keep sections: reading, language, adoption rule, token saving, session decision, reading rules, change rules, git, changelog.
2. Write a `PROJECT_MAP.md` using the core structure in `sablonlar/PROJECT_MAP.dbs-cekirdek.md` (sections 1-7 core, 8 modules with unique `###` names, 9 maintenance).
3. Add `docs/SESSION_HANDOFF.md` from `sablonlar/`; re-measure the cost constants.
4. Add `.claude/agents/Explore.md` (Sonnet, read-only, project read rules).
5. Copy hooks from `scriptler/dbs-ornek/`; adjust paths, scope areas (`map_guard` AREAS), skip lists; register in `.claude/settings.json`.
6. Add `.gitignore` lines: `.claude/settings.local.json`, `.claude/token-usage/reports/`, `.claude/token-usage/outputs/`.
7. Adapt skills only under the adoption rule.
8. Commit tooling with `chore:` so regime measurement works.
