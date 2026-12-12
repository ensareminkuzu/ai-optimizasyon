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
