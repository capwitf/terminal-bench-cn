# Derived synthetic artifacts — do not publish

These files are mechanically produced from `../synthetic_trials.jsonl` by the
project analyzer.  Their generic filenames are an analyzer convention, not an
assertion that they are official benchmark results.

`summary.json` records `publication_eligible: false`; `scripts.check_paper`
intentionally rejects it.  Do not copy `results.tex`, `results_table.tex`, or
`leaderboard.md` into the paper or an official leaderboard.
