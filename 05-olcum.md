# 05 - Olcum

Kanitsiz kural sisirir: her kural bir olcumle eklenir ya da sonradan olculur; ise yaramayan kaldirilir.

## Araclar (DBS)

- `token_report.py` (Stop hook, async): reads the session transcript (real API usage counters, not estimates) and writes per-prompt report: step summary (understanding, reading, editing, test, browser, sub-agent, wrap-up, answer, compaction) and every API call with its tools. Also parses the "Oturum karari" line for an estimate-vs-actual table (`calibration.csv`). Reports are git-ignored (they contain prompt quotes).
- `token_regime_report.py` (`composer token-regimes`): places every prompt into the "regime" active at its time (each commit that touched token rules/tooling), groups by rough task type (meta / ui / git / other, scored by distinct keyword matches; `--list` prints each prompt's type), prints units/call, context/call, cache write and output share, calls/prompt, sub-agent model cost, and running cost of hook notes.

## Birim

input 1, cache read 0.1, 1h cache write 2, 5-min cache write 1.25, output 5.

## Olculen degerler (DBS, 2026-12-12)

| Metrik | Once | Sonra |
| --- | --- | --- |
| Units per call | 34.5k | ~22-25k |
| Context per call | ~201-229k | ~125-150k |
| Hook notes running cost | - | 0.05% of total |
| Avoidable re-exploration | - | ~1-1.5% of total |
| Editing prompts without CHANGELOG | 14 / 50 | hook added |
| Calls per prompt (regime report) | 13.5 | ~4.6-6.3 |
| Median units per prompt (regime report) | 237k | ~52-119k |

Per-call savings do not prove per-task savings; check calls/prompt and median units/prompt within the same task type. Here calls/prompt fell too, so per-task savings exceed per-call. Limits: 136 prompts, 9-25 per regime; this mixes all task types and later prompts are mostly tooling work, so tasks may simply be smaller. Same-task-type numbers: see "UI olcumu" below (the first per-type split misfiled half the UI prompts as "meta", so it was dropped).

## UI olcumu (DBS, 2026-12-13)

After 14 real UI tasks (33 prompts; counted by hand, see below), re-run with the fixed classifier (R0 baseline vs R6, after map-check/changelog hooks):

| Metric (UI tasks) | R0 (15 prompts, 358 calls) | R6 (31 prompts, 385 calls) |
|---|---|---|
| Units per call | 36.2k | 20.4k (-44%) |
| Avg context | 253k | 116k (-54%) |
| Calls per prompt | 23.9 | 12.4 |
| Median units per prompt | 659k | 154k (-77%) |

Cache-write share rose (15.6% -> 25.8%) from more frequent session splits; still a net win. Task sizes differ, so per-call is the safer number.

### UI per task and quality (manual labels, DBS, 2026-12-13)

Prompts were grouped into tasks by hand (one deliverable = one task, roughly one CHANGELOG entry), including compact continuations, approvals and login checks that belong to a UI task. Corrections were labeled by hand: **hard** = the user reports a defect or unmet requirement in work the agent delivered earlier; **taste** = the user rejects a delivered result on preference.

| Metric (UI tasks) | R0 (9 tasks, 24 prompts, 457 calls) | R6 (14 tasks, 33 prompts, 396 calls) |
|---|---|---|
| Calls per task (median) | 54 | 26 (-52%) |
| Units per task (median) | 1.33M | 431k (-68%) |
| Units per task (mean) | 1.74M | 577k (-67%) |
| Hard corrections per task | 0.22 (2) | 0.29 (4) |
| Taste corrections | 2 | 1 |
| Tasks with a test run / last test passed | 6/9, 6/6 | 10/13, 10/10 (UI-classified prompts) |

- Per-task cost fell ~2/3 in this observational comparison; how much of it is the rules and how much is smaller tasks cannot be separated here (see the controlled experiment below: no saving on short single-task sessions). Quality proxies show no measurable change: 2 vs 4 hard corrections is within noise at this sample size (a change smaller than ~2x cannot be detected).
- "~20 UI tasks" was an overcount: 14 tasks (33 prompts) in R6.
- Observational, not controlled: different tasks before and after; R0 tasks were larger redesigns (new design language), R6 more targeted screens.
- A keyword rule for corrections matched the manual labels 7/8 with 2 false positives; use it only as a pointer, label by hand.
- Scripts: `scriptler/dbs-ornek/is_kalite/` (`extract.py` -> per-prompt rows, `analyze.py` + `labels.json`). Labels are row indexes of that extraction; they hold no prompt text and must be redone if the transcript set changes.

## Kontrollu deney: kisa, tek isli oturumlar (DBS, 2026-12-13)

Same code (`5dad547`), same prompt text, same model (Opus 5.5), fresh session per run, no user input during the run. Only the agent setup differs:
- **A (old):** pre-rules `AGENTS.md` (3.7 KB) and map (15 KB); no project hooks, no Explore agent, no skill limits.
- **B (current R6):** `AGENTS.md` (8.4 KB), section-read map, 5 hooks, Explore agent, skill limits.

Each arm ran in its own clone without a remote (push impossible), reset between runs (code, DB, project memory). 2 real tasks x 2 arms x 2 runs, arm order alternated.

| Task | A: calls / units per run | B: calls / units per run | B vs A |
|---|---|---|---|
| Sticky top bar (CSS) | 14, 17 / 231k, 234k (mean 233k) | 22, 30 / 272k, 340k (mean 306k) | +31% |
| Receipt preview (controller + 4 views + test) | 13, 15 / 220k, 235k (mean 228k) | 11, 11 / 150k, 162k (mean 156k) | -32% |
| First-call context | 62k | 58k | -6% |
| Mean context | 79-81k | 67-75k | -10-15% |

- **Cost:** about even on these tasks (mean 230k vs 231k per run). B's extra on the top bar was browser verification (it scrolled the page; A did not); per call B was still cheaper (11-12k vs 14-17k). On the receipt task B read less and finished in fewer calls.
- **Quality:** all 8 runs pass the suite (46 tests). The 4 top-bar runs produced byte-identical code. The 4 receipt runs are functionally equal; a blind rubric (correctness, security, tests, UX/a11y, simplicity; 0-2 each, one rater, key opened after scoring) gave A +0.5/10 in both pairs: A's longer runs wrote broader tests (security regression, admin access) and screen-reader text. Small, within noise, but a possible cost/thoroughness trade-off.
- **What it shows:** on short, fresh, single-task sessions the rules give no measurable saving and do not hurt quality. The large observational per-task saving is most likely from long sessions (context 253k -> 116k), which this experiment did not exercise (context never above 87k). The long-session experiment below tested it: the saving grows only weakly (about -10% over 4 prompts).
- **Limits:** 2 tasks, 2 runs per arm; one run had a user message after the agent's turn (excluded); the user-level guide hook ran in both arms; rater had seen the diffs before writing the rubric (not the key).

## Kontrollu deney: uzun oturum (DBS, 2026-12-15)

Same code (`ca40dee`), same model (Opus 5.5), same 4 prompts sent in order into one session per arm, no other user input. A = pre-rules `AGENTS.md`/map, no hooks, no Explore, no skill limits; B = current R7 setup (hooks, session rule, helpers). Clones without remotes; every prompt's change committed in both arms (A by a separate commit turn, counted; B inside its turn). Tasks: live-search report links, live header counts, dues matrix overflow at 360/390/768 px, shared tab error handling across all tabbed forms plus dialog focus return. At prompt 4 B's session rule fired (~45 calls vs threshold 21) and B handed off to a fresh session; B's prompt 4 counts only the new session, the decision/brief turns (100.6k) are shown separately.

| Prompt | A: calls / units | B: calls / units | B vs A | Context (max) A / B |
|---|---|---|---|---|
| 1 report links | 24 / 463.0k | 27 / 386.9k | -16% | - |
| 2 header counts | 14 / 269.7k | 18 / 262.6k | -3% | 135k / 107k (after p2) |
| 3 dues matrix | 22 / 494.3k | 23 / 392.4k | -21% | 169k / 131k |
| 4 tabbed forms (B: new session) | 47 / 1465.5k | 61 / 1367.2k | -6.7% | 254k / 173k (first call 60k, mean 129k) |
| Total | 107 / 2692.5k | 129 / 2409.1k | -10.5% | |
| Total incl. B decision/brief turns | | +5 / +100.6k | -6.8% | |

- **Cost:** B was cheaper on every prompt, -10.5% overall (-6.8% with the handoff decision turns). B made more calls (129 vs 107) but each was cheaper because its context stayed smaller.
- **Handoff:** the session rule worked as written (threshold note, decision line, brief, fresh session from 60k). But the new session's context grew back to 173k during the large task and it made 61 calls vs A's 47, so prompt 4 saved only ~7%, and ~0% once the decision/brief turns are counted. The split pays off only when the remaining work is much smaller than the context it drops.
- **Overhead:** B's changelog Stop hook cost one extra call (~10-14k) per prompt, because B ended its turns while background browser checks were still running and the hook fired before the entry was written.
- **Quality:** both clones pass the suite (A 69, B 71 passed, 4 skipped). Blind rubric (correctness, security, tests, UX/a11y, simplicity; 0-2 each, one rater, key opened after scoring) gave every pair a tie: 9/9, 10/10, 10/10, 9/9. Prompt 3's CSS fix was byte-identical. Prompt 4 differed in approach: B rendered the error tab on the server plus JS (correct first paint, works without JS, but per-screen field lists); A used one JS contract (no lists, also covered certificate filter tabs, but dropped the server-side tab and the no-JS path). Both met all acceptance criteria in the diff and tests.
- **What it shows:** the rules save cost in long sessions too, but only modestly (~10% over 4 prompts, vs ~0% in short sessions), and quality is unchanged. The saving grows only weakly with context; the observational 253k -> 116k per-task saving is not reproduced by the rules alone and most of it likely came from smaller tasks.
- **Limits:** one run per arm (within noise), one rater, and later diffs were recognizable as continuations of earlier ones, so blindness after prompt 1 was weak. Prompt 4 was sent with warm caches, so the cold-cache rule did not fire; Explore and `test_digest` did not fire either. Data: `D:/Sandbox/dbs-deney-results/` (log, blind diffs, scores, key).



R7 starts with the 2026-12-13 `chore:` commit adding `composer verify`, `composer changelog-add`, `scripts/sub.py`. After 15-20 tasks, compare the report's "finish prompts" table (prompts that wrote CHANGELOG) R6 vs R7: median calls per finish prompt, and helper vs manual counts per prompt. R6 baseline: 24 finish prompts, median 12 calls, cl_manual 1.83, chk_manual 2.71, py_edit 2.21 (R6 already holds the first helper runs). Expected: finish-prompt calls -2..3, manual counts near 0, total -8..15% (olculmedi).

## Olcum aliskanligi

- After each tooling change, commit it with `chore:`/`docs:` so the regime report can split before/after.
- Re-run the regime report after several real tasks, not right after the change.
- Note "olculmedi" in a guide item when the effect is only estimated.
- Report per-task (median units/prompt, calls/prompt by task type) next to per-call numbers.
- Experiment clones: in the setup script check `pwd` after every `cd` and stop on any failure; a failed clone left one script running in the real repo, overwrote an uncommitted file and committed the rest. If `git clone` fails on dubious ownership, clone from `git bundle create x.bundle HEAD main` instead of changing global config.
- Check an observational saving with a small controlled run (same code, same prompt, both setups, fresh clones without a remote) before generalizing it; say which situation it covers (short vs long sessions).
- Before trusting per-type numbers, list the prompts with their type (`--list`) and spot-check: first-match keyword rules misfile tasks (e.g. bare "oturum"/"commit", session-brief boilerplate naming AGENTS.md/CHANGELOG); score by distinct matches instead. In DBS this hid half of the UI prompts under "meta".
