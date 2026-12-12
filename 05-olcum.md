# 05 - Olcum

Kanitsiz kural sisirir: her kural bir olcumle eklenir ya da sonradan olculur; ise yaramayan kaldirilir.

## Araclar (DBS)

- `token_report.py` (Stop hook, async): reads the session transcript (real API usage counters, not estimates) and writes per-prompt report: step summary (understanding, reading, editing, test, browser, sub-agent, wrap-up, answer, compaction) and every API call with its tools. Also parses the "Oturum karari" line for an estimate-vs-actual table (`calibration.csv`). Reports are git-ignored (they contain prompt quotes).
- `token_regime_report.py` (`composer token-regimes`): places every prompt into the "regime" active at its time (each commit that touched token rules/tooling), groups by rough task type, prints units/call, context/call, cache write and output share, calls/prompt, sub-agent model cost, and running cost of hook notes.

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

## Olcum aliskanligi

- After each tooling change, commit it with `chore:`/`docs:` so the regime report can split before/after.
- Re-run the regime report after several real tasks, not right after the change.
- Note "olculmedi" in a guide item when the effect is only estimated.
