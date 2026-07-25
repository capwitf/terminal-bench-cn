# v0.1 bilingual parity review

For each 001 through 005 pair, reviewers compared the Chinese and English instructions against the same acceptance checklist:

| Task | Shared acceptance | Translation-only difference | Review |
|---|---|---|---|
| 001 | exact dev dependencies, local hooks, clean checks, no suppression | natural-language instruction | approved |
| 002 | remove BOM, import and behavior preserved, no encoding workaround | natural-language instruction | approved |
| 003 | ESM flat config, legacy removal, three live rules, offline dependencies | natural-language instruction | approved |
| 004 | fields, manager behavior, restore, hard delete, migrations | natural-language instruction | approved |
| 005 | workspace paths, names, workspace protocol, fixed pnpm and Turbo, frozen offline install | natural-language instruction | approved |

No prompt adds language-specific hints, requirements, test names, or acceptance criteria. Machine enforcement of shared configuration and non-instruction content is in scripts/check_tasks.py.
