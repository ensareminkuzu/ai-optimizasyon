# 04 - Otomasyon (Hook'lar)

Ortak ilkeler:
- Hooks never block the session on their own errors: wrap in `try/except: pass`, run as `python -I "<path>" 2>/dev/null || true`, standard library only.
- A blocking Stop hook checks `stop_hook_active` and blocks at most once (no loops).
- Notes to the model are short (~50-80 tokens) and prefixed (`[baglam]`, `[cikti]`, `[harita]`, `[changelog]`, `[rehber]`) so their running cost is measurable.
- New or changed hooks apply only to sessions opened afterwards.

## Hook listesi

| Hook | Olay | Ne yapar | Tur | Kaynak |
| --- | --- | --- | --- | --- |
| `context_guard.py` | UserPromptSubmit | Context > 110k: threshold note; cold cache: user message | Token | `scriptler/dbs-ornek/` |
| `output_guard.py` | PostToolUse | Trims Bash > 4k tokens to head/tail + file; warns for other tools | Token | `scriptler/dbs-ornek/` |
| `map_guard.py` | PostToolUse `Edit\|Write` | Runs `map_check.py` when map-covered files change; notes problems once per session | Kalite | `scriptler/dbs-ornek/` |
| `changelog_guard.py` | Stop | Files changed this turn but no CHANGELOG entry: block once | Kalite | `scriptler/dbs-ornek/` |
| `token_report.py` | Stop (async) | Per-prompt cost report from transcript (md + csv) | Olcum | `scriptler/dbs-ornek/` |
| `rehber_guard.py` | Stop (user-level) | Agent/token config changed this turn but guide not updated: remind once | Rehber | `scriptler/` |

Project hook registration example: `sablonlar/settings.dbs-ornek.json` (uses `$CLAUDE_PROJECT_DIR`).

## Ajan yardimci komutlari

### Tekrar eden komut zincirlerini scripte cevir
- Ne: Mine the transcripts for Bash commands the agent rewrites in every task and turn each into one short-output script: finish checks (`composer verify`: build, view:cache, test, map-check, git status), changelog insertion (`composer changelog-add`), multi-replace edits (`scripts/sub.py` heredoc).
- Neden: In DBS, of 531 Bash calls in 21 sessions, ~100 touched CHANGELOG (peek + python heredoc + CRLF fix), ~130 were hand-built build/test/map/git chains, ~80 re-declared the same `def sub()` helper. Each costs extra calls and output tokens, and CRLF/partial-write mistakes.
- Nasil: `scriptler/dbs-ornek/verify.py` (passing step = 1 line, failing step = last 30 lines, exit 1), `changelog_add.py` (fields as args, inserts below template, keeps EOL, rejects non-ASCII), `sub.py` (all blocks validated before any write, keeps EOL). Mention them in AGENTS.md (Writing/Finish lines, changelog rule) so new sessions use them. Find candidates with a transcript scan grouping `tool_use` Bash commands by regex and summing `tool_result` length.
- Kanit: olculmedi (added 2026-12-13; re-run `composer token-regimes` after several tasks).
- Bagimlilik: Genel (scripts: Proje (DBS))
- Durum: Deneme

### Push sonrasi CI izleme (git'te post-push hook yok)
- Ne: After a push to main, a detached watcher waits for the CI run of that commit and shows a desktop notification ("deploy edilebilir" / "build basarisiz").
- Neden: Git has no post-push hook; without a signal the user deploys before CI finishes and pulls the old build. Polling from the agent's own turn costs a call per check.
- Nasil: One script with three modes: foreground (`composer ship` = push + wait), `--detach`, `--hook` (Claude Code PostToolUse `Bash|PowerShell`: matches `git push` to main only at command position (not text inside sed/echo) and only in this repo (`git -C`, last `cd` before the push, `To <url>` vs origin), skips tags/other branches and failed pushes, spawns the watcher detached, returns one `additionalContext` line). Uses `gh run list --commit <sha>`; Windows toast via PowerShell WinRT with MessageBox fallback. DBS: `scripts/watch_deploy.py`.
- Kanit: matching tested on sample commands; watcher on a finished run: success, exit 0. Toast visibility not confirmed yet.
- Bagimlilik: Claude Code (hook) + Genel (script, `gh`)
- Durum: Deneme (2026-12-13)

### Hook JSON ciktisini ASCII escape ile yaz (Windows)
- Ne: Hook scripts print their JSON with plain `json.dumps(obj)` (default `ensure_ascii=True`), never `ensure_ascii=False`.
- Neden: On Windows, Python's stdout to a pipe uses the ANSI code page (cp1254 on Turkish systems). Any glyph outside it (`✓ ⨯ ▕ ➜` from test runners, emoji, CJK) raises UnicodeEncodeError; with the usual fail-open `except: pass` the hook exits silently, so the feature just stops working with no error. In DBS, `output_guard.py` never trimmed `php artisan test` output for this reason.
- Nasil: Drop `ensure_ascii=False` from every hook `print(json.dumps(...))`; Claude Code decodes `\uXXXX` escapes. For scripts that print raw text to the console, call `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`. To test a fail-open hook, re-run it with the `except` re-raising.
- Kanit: simulated PostToolUse input with test glyphs: before, empty output (UnicodeEncodeError on U+2595); after, valid JSON with the trimmed output. Fixed in all `scriptler/` and `tanitim/scriptler/` hooks (2026-12-15).
- Bagimlilik: Genel (Windows + Python hooks)
- Durum: Aktif

### Basarisiz test ciktisini ozetle
- Ne: When tests fail, show a digest of every failure (title, message, file:line + failing line, non-vendor frames, summary) instead of the last N lines.
- Neden: Last-30-lines shows only the final failure; the agent spends extra calls reading the full output to find the others.
- Nasil: `scriptler/dbs-ornek/test_digest.py` (parses Laravel Collision output; returns None if no FAILED blocks, so callers fall back to the tail). Used by `verify.py` on a failing test step and by `output_guard.py` as the head of a trimmed `artisan test` result. Idea from fastsh (see `11-dis-kaynak-kararlari.md`).
- Kanit: probe with 3 failing tests: all 3 shown in ~17 lines vs 66 raw lines. Call savings olculmedi.
- Bagimlilik: Proje (DBS; parser is Collision-specific, idea is Genel)
- Durum: Deneme (2026-12-15)

## Tur baslangici tespiti

`changelog_guard.py` and `rehber_guard.py` find the turn start as the timestamp of the last *human* prompt in the transcript (not tool results, meta or compact-summary rows), minus 2 s slack. A file counts as changed this turn if `git status` lists it and its mtime is after turn start. Files left uncommitted from before the session are thus ignored.

## Bilinen sinirlar

- `map_guard` does not see files written via Bash; run the check by hand.
- Token estimate = chars / 4; Turkish text may be slightly more.
- PostToolUse runs Python on every tool call (~50 ms).
- A side session in the desktop app could not write under `.claude/`; files were prepared elsewhere and copied by the parent session.

## rehber_guard kurulumu (user-level)

Registered in `~/.claude/settings.json` so it works in every project:

```json
{
  "hooks": {
    "Stop": [
      { "hooks": [ { "type": "command",
        "command": "python -I \"D:/Ensar Emin Kuzu/AI Optimizasyon/scriptler/rehber_guard.py\" 2>/dev/null || true",
        "timeout": 15 } ] }
    ]
  }
}
```

Watched paths (in the project repo): `AGENTS.md`, `CLAUDE.md`, `PROJECT_MAP.md`, `.claude/**` (except `settings.local*`, `token-usage/reports|outputs`), `docs/SESSION_HANDOFF.md`, `scripts/*token*`, `scripts/map_check.py`. Silent when the guide repo itself has a file modified this turn, or when the project is the guide repo. Override guide location with env `AI_REHBER_DIR`.
