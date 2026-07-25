# Illustrative synthetic results — not an experiment

This directory is a **worked, synthetic example** for checking the result
schema, analysis command, and paper-table layout while a compatible Codex
Responses/WebSocket provider is unavailable.  It is not a Harbor run, does
not contain model outputs, and must not be described as an official,
empirical, reproduced, or leaderboard result.

The fifty 0/1 outcomes and all durations below were deliberately invented as
a balanced illustration.  They are stored outside `results/` so the immutable
real-run archive and the v0.1 paper pipeline cannot accidentally treat them
as data.

Regenerate the derived files with:

```powershell
python -m scripts.analysis examples/illustrative-v0.1/synthetic_trials.jsonl --out-dir examples/illustrative-v0.1/derived --seed 20260717
```

Expected illustrative metrics:

| Metric | Value |
|---|---:|
| Chinese micro pass rate | 0.640 |
| English micro pass rate | 0.640 |
| Macro Chinese minus English | 0.000 |
| Overall micro pass rate | 0.640 |

The bootstrap interval is a property of these fabricated binary values.  It
does not characterize any model or language ability.
