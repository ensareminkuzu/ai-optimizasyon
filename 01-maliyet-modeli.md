# 01 - Maliyet Modeli

Diger tum kurallar bu modelden turer. Harness degisse de mantik ayni kalir; yalniz katsayilar degisebilir.

## Temel gercekler

- Every API call re-sends the whole conversation. A line that enters context is paid again on every later call.
- With prompt caching, re-reading cached context is cheap but not free. Relative weights (Anthropic pricing, input = 1): cache read 0.1, 5-min cache write 1.25, 1-hour cache write 2, output 5 (thinking counts as output).
- So a call costs roughly `0.1 x context + new tokens written + 5 x output`.
- Measured in DBS (2026-12): 62-65% of total cost was cache reads (same context re-read), 21% cache writes. Average context was ~201k tokens per call before optimization.

**Conclusion:** the biggest lever is a *short context*, not shorter answers.

## Cache davranisi

- Cache expires (1 hour in Claude Code desktop). After a long pause the first call rewrites the whole context: ~2 x context units.
- Switching model mid-session rewrites the whole cache (~2 x context). Pick model and fast mode at session start.
- Effort changes are cache-safe on 5.5 models.

## Yeni oturum mu, devam mi?

Measured in DBS: a fresh session has ~72k fixed load; opening ~66k units + writing a handoff note ~20k units, so a switch costs ~85k units. With a good handoff note the new session works at ~90k context.

- Warm cache threshold: switching pays off if remaining work exceeds `N = 85k / (0.1 x (context - 90k))` calls.
- Cold cache (>= 60 min idle): `N = (85k - 1.9 x context) / (0.1 x (context - 90k))`, min 1. Above ~45k context, a new task after a long pause is always cheaper in a new session.

| Context | 120k | 140k | 160k | 200k | 250k |
| --- | ---: | ---: | ---: | ---: | ---: |
| Warm threshold (calls) | 29 | 17 | 13 | 8 | 6 |

How N is set: the model estimates it from the request scope using the measured task sizes below; the hook only supplies context size and threshold M. `token_report.py` compares the estimate with the actual call count (`calibration.csv`). Scope affects the decision only indirectly: big outputs grow context (lower M), a cold cache drops M to 1, and ~40+ calls with independent parts triggers the split rule regardless of M.

Measured task sizes (DBS): commit / small fix 3-10 calls, single-role browser test 3-14, small feature + test ~22, single-screen design 15-30, multi-screen redesign / multi-request 60-80.

## Tasinabilirlik notu

- Re-measure the constants (`SWITCH`, `BASE_NEW`) on a new harness or machine: fixed load depends on system prompt, tool list, skills, connectors.
- If a harness has no caching, the gap between "continue" and "new session" grows: short sessions matter even more.
