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

After ~20 real UI tasks, re-run with the fixed classifier (R0 baseline vs R6, after map-check/changelog hooks):

| Metric (UI tasks) | R0 (15 prompts, 358 calls) | R6 (31 prompts, 385 calls) |
|---|---|---|
| Units per call | 36.2k | 20.4k (-44%) |
| Avg context | 253k | 116k (-54%) |
| Calls per prompt | 23.9 | 12.4 |
| Median units per prompt | 659k | 154k (-77%) |

Cache-write share rose (15.6% -> 25.8%) from more frequent session splits; still a net win. Task sizes differ, so per-call is the safer number.

## Yardimci komut olcumu (DBS, R7 bekliyor)

R7 starts with the 2026-12-13 `chore:` commit adding `composer verify`, `composer changelog-add`, `scripts/sub.py`. After 15-20 tasks, compare the report's "finish prompts" table (prompts that wrote CHANGELOG) R6 vs R7: median calls per finish prompt, and helper vs manual counts per prompt. R6 baseline: 24 finish prompts, median 12 calls, cl_manual 1.83, chk_manual 2.71, py_edit 2.21 (R6 already holds the first helper runs). Expected: finish-prompt calls -2..3, manual counts near 0, total -8..15% (olculmedi).

## Olcum aliskanligi

- After each tooling change, commit it with `chore:`/`docs:` so the regime report can split before/after.
- Re-run the regime report after several real tasks, not right after the change.
- Note "olculmedi" in a guide item when the effect is only estimated.
- Report per-task (median units/prompt, calls/prompt by task type) next to per-call numbers.
- Before trusting per-type numbers, list the prompts with their type (`--list`) and spot-check: first-match keyword rules misfile tasks (e.g. bare "oturum"/"commit", session-brief boilerplate naming AGENTS.md/CHANGELOG); score by distinct matches instead. In DBS this hid half of the UI prompts under "meta".
