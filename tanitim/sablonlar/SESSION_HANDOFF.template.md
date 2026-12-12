# Session Split and Handoff

Read only when splitting work or handing off to a new session.

## 1. Cost model (re-measure on your setup)

Units: input 1, cache read 0.1, 1h cache write 2, output 5.

- Each call re-reads the whole context: ~0.1 x context + new writes + output.
- New session fixed load ~<72>k tokens; opening ~<66>k units + writing the note ~<20>k: switch ~<85>k units.
- With a good note the new session works at ~<90>k context.
- Warm threshold: switching pays off if remaining work > N calls, N = SWITCH / (0.1 x (context - BASE_NEW)).
- Cold cache (>= 60 min idle): N = (SWITCH - 1.9 x context) / (0.1 x (context - BASE_NEW)), min 1.

| Context | 120k | 140k | 160k | 200k | 250k |
| --- | ---: | ---: | ---: | ---: | ---: |
| Threshold (calls) | 29 | 17 | 13 | 8 | 6 |

## 2. Split decision

- Split: total estimate ~40+ calls and parts are independent (different files, order irrelevant, no part waits for another's result).
- Do not split: parts touching the same files, landing in one change, or depending on each other. Keep them in one session or hand off sequentially.
- Parallel sessions in one folder: each note says "only these files"; no commits or branch switches; each re-reads `CHANGELOG.md` right before adding its entry.
- The verification step is never split; the originating session runs it.

## 3. Handoff note template (<= ~1500 tokens)

Verify every path and line with `rg`/`ls` before sending. No code dumps; give paths and line ranges.

```
# Handoff: <short title>
Origin session: <id>. Date: <YYYY-MM-DD>

## Goal
<1-3 sentences>. Done means: <measurable result>.

## Decisions (not re-litigated)
- User-approved choices, in the user's own words.
- Rejected options and why.

## Where to work
- `path/file:120-160` - what changes

## Read list (only these)
- PROJECT_MAP.md section 8 "<module>" block and the files above.
- Expected reads: ~<n> files.

## Don't
- Files not to touch / out of scope. No commit/push unless asked.

## Verification
- `<test command> --filter=<Test>`; full suite once if needed.
- Browser: <page>, <role>; where test credentials are.

## Closing
- CHANGELOG entry; PROJECT_MAP update if map info changed.

## Missing info
- First `rg` in the listed files. Still missing: one question to the origin session. No broad exploration.
```

## 4. Pre-send check

1. Can the new session start editing within 3 calls using only AGENTS.md + PROJECT_MAP.md + this note?
2. Are user decisions and rejected options written down?
3. Are paths/lines current; are verification command and role/page clear?
4. Does the note hold only what the task needs, not a conversation summary?

Any "no": finish the note. An incomplete note makes the new session re-explore and costs more than it saves.
