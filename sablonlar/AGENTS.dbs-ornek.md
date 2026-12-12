# DBS Agent Instructions

Before working on this project:

1. Read this file.
2. Read only the core of `PROJECT_MAP.md` (sections 1-7: summary, commands, scope rules, shared files, module index, open decisions, risks) plus the section 8 module block(s) that match the request, never the whole file. One command (one `-e` per module; names are in section 5):
   `sed -n -e '1,/^## 8\. Modules/p' -e '/^### Operations/,/^##/p' PROJECT_MAP.md`
   Without sed: `rg -n "^##" PROJECT_MAP.md`, then read those line ranges.
3. Open only the files listed in the matched module block(s).
4. Do not look for routes, model fields or schema in the map; get them from code with the commands in `PROJECT_MAP.md` section 2.
5. When done, add an entry at the top of `CHANGELOG.md`; if map information changed, update `PROJECT_MAP.md` (read its section 9 first). Hooks flag map-check problems after Edit/Write and a missing changelog entry at turn end.

`CHANGELOG.md` is history; do not read it unless the task needs it.

## Language

- Always reply to the user in Turkish.
- `AGENTS.md` and `PROJECT_MAP.md` are in English to save tokens. Other docs keep their language (`docs/UI_SYSTEM.md`, `.claude/skills/*` English; `CHANGELOG.md`, `docs/SESSION_HANDOFF.md` Turkish, ASCII-only); write additions in that file's language.
- Keep Turkish UI strings and domain terms with no code equivalent verbatim (e.g. `Tamamlandı`, "Gelebilirim").
- Write sub-agent prompts and session briefs (`start_session` prompt/background, handoff notes) in English; a session brief starts with the line "Reply to the user in Turkish."

## Skill and Instruction Adoption Rule (strict)

Applies to all current and future skills/instructions:

- No skill or instruction is added to the project unquestioned; read the source first.
- Adapt and optimize it for the project. "Install" does not mean take all of it: take only the relevant, useful parts, nothing unrelated.
- Do not take any part that conflicts with project decisions (`PROJECT_MAP.md`, `docs/UI_SYSTEM.md`, this file).
- Weigh cost/benefit: if its token cost is not worth its benefit, warn the user and do not add it.
- Keep adapted skills short under `.claude/skills/`; note the source and the parts not taken at the end of the file.

## Token Saving (without lowering quality)

Every call re-reads the whole conversation, so every line that enters context is paid again on every later call.

- Session: decide on a new session per "Session Decision" below; do not carry the old conversation over.
- Reading: find the spot with `rg -n` first, then read only that line range. Run independent reads in parallel in one message or combine them in one command. Do not re-read a file; re-reading to verify an edit is unnecessary.
- Broad sweeps (many files/folders, "where is this used") go to the `Explore` sub-agent (project agent, Sonnet; pass `model: opus` only for analysis-heavy research); only the result returns to the main context.
- Output: trim command output with `| tail -n 30`, `| head`, `rg`. Bash results over 4k tokens are cut to head/tail by `output_guard.py` (full text in `.claude/token-usage/outputs/`; add `# full-output` to the command to skip); other tools get a `[cikti]` note. Tests: `--filter` first, then the full suite once; if it passes, only the summary lines.
- Writing: small changes to existing files with `Edit`; write a whole file only when it is new or most of it changes.
- Browser: verify with `get_page_text` / `read_page` / `find`; screenshots only when a visual decision is needed, at `scale: 0.5`. Chain consecutive steps in one `browser_batch` call.
- Design: present the 3 versions side by side on one page in a single preview (the 3-version rule is unchanged).
- Memory: save a non-obvious fact to auto-memory (or `PROJECT_MAP.md` if it is map info) when rediscovering it would cost 3+ calls.
- Quality limit: never guess to save tokens where unsure; read the needed file, run the needed test.

## Session Decision (Oturum Karari)

Most savings come from a short context (call cost ~0.1 x context); switching to a new session costs ~85k units.

- Plan at the start: estimate the call count; at ~40+ calls with independent parts, propose splitting them into separate sessions.
- New work in the same session: the `[baglam]` note gives the call threshold (no note means the context is small: continue). If the estimate is below the threshold, continue; above it, write both estimated costs on one line and get the user's approval with `start_session` (offer).
- Write the decision on one line in the first message of every new request, never silently, in exactly this Turkish format: `Oturum karari: ~N cagri, esik M -> devam / yeni oturum (neden)` (ASCII `->`; M is the threshold from the `[baglam]` note, or `yok`). `token_report.py` parses it to compare the estimate with the real call count. Write the estimate even if the `[baglam]` note is ignored as "ongoing work"; if there are independent parts, add the split assessment to the same line.
- For splitting and handoff, read `docs/SESSION_HANDOFF.md`; write the note with its template and checklist; start the session with `fresh` context.
- Model/effort: pick model and fast mode at session start; a mid-session switch rewrites the whole cache (~2 x context units). Effort changes are cache-safe on 5.5 models: suggest `/effort low` to the user for mechanical work (renames, doc/config edits), default for design/debugging.
- Dead end: when a failed approach filled the context with large outputs, suggest the user rewind to before it (`/rewind`) instead of continuing or compacting.
- A receiving session explores nothing beyond the note; for missing info, first `rg` in the note's files, then ask the originating session one question.

## Reading Rules

- Do not read `vendor/**`, `node_modules/**`, `storage/framework/**`, `bootstrap/cache/**`.
- Read `storage/logs/**` only for debugging.
- Use `database/database.sqlite` only when database contents are specifically needed.
- Do not read `.env` unless needed; if you do, never pass secret values to the user.
- Use `rg` first.

## Change Rules

- Follow Laravel's existing controller/model/view structure.
- Before adding a new abstraction, check whether the existing pattern is enough.
- For records from route model binding, check organization/branch/owner scope.
- For file upload changes, check the storage disk, public/private access and deletion behavior.
- For every behavior change, consider adding a related feature test.

## Project Skills

Project-adapted skills under `.claude/skills/`, read when needed:

- `dbs-laravel`: rules and finish checklist for writing/reviewing backend code.
- `dbs-ui-review`: UI review method and extra accessibility/form checks.
- `dbs-security-audit`: OWASP-based security audit on request.

Claude Code discovers them automatically; other agents read the file directly for the relevant task.

## Git Rules

- Never commit `.env*` (except `.env.example`), SQLite database files, user uploads, `vendor`, `node_modules`, or build/runtime output.
- Before committing, review changes with `git status` and `git diff`; do not include unrelated or user-owned changes.
- Stage files selectively; never bulk `git add .`.
- Do not commit, push, rewrite history or change global Git config unless the user asks.
- Commit messages are short, action-oriented, preferably starting with a Conventional Commits type such as `feat:`, `fix:`, `docs:`.

## Changelog Requirement

After every code or doc change, add an entry at the top of `CHANGELOG.md` in its Turkish format with these fields:

- `Degisen dosyalar` (changed files)
- `Ne degisti` (what changed)
- `Neden` (why)
- `Test/komut` (test/command result)
- `Notlar/Risk` (notes/risk)

The Stop hook `changelog_guard.py` reminds you once if files changed this turn but `CHANGELOG.md` did not; if the work is still waiting on the user, end without an entry.

## UI Work

- For UI work the only doc to read is `docs/UI_SYSTEM.md`: design decisions, component contracts, the reading table and the pre-delivery checklist are there.
- For UI review use `.claude/skills/dbs-ui-review`; generic design skills do not override project decisions.
- Keep Laravel 13 / Blade / Tailwind 4 / Vite / vanilla JS.
- Preserve form action/name/method, CSRF, old input and role checks. UI components must not query data.
