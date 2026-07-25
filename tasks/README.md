# Task authority and bilingual parity

The only authoritative v0.1 task packages are tasks/001-zh through tasks/005-zh and tasks/001-en through tasks/005-en. Each package follows Harbor 0.19.0 exactly:

  task.toml
  instruction.md
  environment/Dockerfile
  tests/test.sh
  solution/solve.sh

For each logical task, every file under environment, tests, and solution is byte-identical across languages. task.toml may differ only in task.name and metadata.language. The instruction is the sole participant-facing language difference and has received the paired acceptance-criteria review captured in docs/PARITY_REVIEW.md.

The old tasks/001 through tasks/005 layout and the untracked harbor_tasks/ staging directory are retired compatibility material. They are never selected by tbcn, structural validation, Oracle verification, or CI and must not be edited as task sources.
