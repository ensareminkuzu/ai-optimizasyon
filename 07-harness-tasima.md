# 07 - Harness Tasima

Ilke ayni kalir, uygulama degisir. Yeni harness'ta once bu tabloyu doldur.

| Kavram | Claude Code | Yoksa ne yapilir |
| --- | --- | --- |
| Always-loaded rules | `CLAUDE.md` / `AGENTS.md` | Harness's rules file (e.g. `.cursorrules`, Codex `AGENTS.md`, system prompt); keep same content |
| On-demand procedures | Skills (`.claude/skills/*/SKILL.md`) | Separate docs; one line in rules: "for X read docs/X.md" |
| Persistent memory | auto-memory dir + `MEMORY.md` index | A `docs/NOTES.md` the agent updates; index kept short |
| Cheap search worker | Sub-agent (`.claude/agents/Explore.md`, model sonnet) | Separate chat on a cheaper model; paste only the conclusion back |
| Output trimming | PostToolUse hook (`output_guard.py`) | Rule: always pipe through `tail`/`head`; wrapper script for tests |
| Context threshold note | UserPromptSubmit hook (`context_guard.py`) | Watch harness's context meter; apply the threshold table in `01` by hand |
| Changelog / guide reminder | Stop hook (`changelog_guard.py`, `rehber_guard.py`) | Git pre-commit hook that checks CHANGELOG is staged; end-of-task checklist in rules |
| Map check | PostToolUse `Edit\|Write` hook | Run `map_check.py` in pre-commit or CI |
| Cost measurement | Transcript JSONL + `token_report.py` | Harness usage export / provider console; adapt the parser |
| Session split / handoff | `start_session`, `fresh` context | New chat + paste handoff note from template |
| Rewind | `/rewind` | Start a new chat from the last good handoff note |
| Model / effort | Model picker, `/effort`, fast mode | Pick per task at chat start; never switch mid-chat if cached |
| Tool/skill load trimming | `settings.local.json` skill overrides, connector toggles | Disable unused extensions/MCP servers per project |

## Kontrol

- Does the harness cache prompts? If not, short sessions matter more (`01`).
- Does it re-send tool schemas each call? Count MCP servers/tools as fixed load.
- Re-measure fixed load of a fresh session before trusting the threshold table.
