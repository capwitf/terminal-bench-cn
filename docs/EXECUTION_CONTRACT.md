# Terminal-Bench-CN v0.1 execution contract

## Pinned software

- Harbor is version 0.19.0 from https://github.com/laude-institute/harbor at commit 0407d891bdf32662185f032a68f0f481ca6629e3. Install it with:

  uv tool install --from "git+https://github.com/laude-institute/harbor.git@0407d891bdf32662185f032a68f0f481ca6629e3" harbor

- The agent is Harbor agent codex using Codex CLI 0.139.0 and model gpt-5.6-terra through the console gateway. The orchestrator's non-secret default gateway URL is `https://apihost.cn/v1`; manifests record the provider label and gateway URL, never the credential.
- The orchestrator and CI require CPython 3.12. The intended execution host is Ubuntu 22.04 or 24.04 on x86_64 with a running Docker Engine Server. The manifest records the Docker client and server version strings separately.
- Task images preinstall the pinned Codex CLI. The host must also report codex-cli 0.139.0 at preflight. Harbor is invoked with agent kwarg version=0.139.0, preventing a replacement install.

## Network and containers

Image builds may reach package registries. The environment and verifier baseline is no-network. Codex is the sole agent-phase exception: the Harbor egress overlay must allow only the configured model gateway, `https://apihost.cn/v1`, without granting package registries or arbitrary egress. Every scheduled item invokes Harbor separately with one attempt and one concurrent trial. Harbor starts a new container for each invocation; the orchestrator first builds the five logical task images once and records each local immutable image ID in the manifest and every trial record.

The schedule seed only shuffles the fixed 5 x 2 x 5 cell list. It does not and cannot make Codex rollouts deterministic.

## Results and sensitive data

Each real run writes a fresh results/<run-id>/ directory and refuses to overwrite one. Its manifest and trials records are JSON. The only environment fields permitted in structured records are platform, platform release, machine, Python, Docker client/server, Harbor, and Codex CLI versions. Tokens, cookies, authorization headers, environment variables, and raw model transcripts are prohibited.

Raw Harbor job directories and redacted command logs are ignored by Git. Structured records retain only a relative artifact reference and a SHA-256 hash.

## Validation commands

Run the no-model checks:

  python -m scripts.check_tasks tasks
  python -m scripts.harbor_verify

Preview the exact v0.1 50-cell order without calling Harbor or a model:

  python -m scripts.tbcn run --dry-run --language both --repetitions 5 --seed 20260717

Run the actual evaluation only on the described Ubuntu host. Enter the console
gateway key once through Codex's secure login command. The orchestrator reads
the resulting local auth file, passes the key directly to each fresh agent,
and never writes it to commands, manifests, records, or logs:

  read -rsp "Console API key: " OPENAI_API_KEY; echo
  printf '%s' "$OPENAI_API_KEY" | codex login --with-api-key
  unset OPENAI_API_KEY
  tbcn run --language both --repetitions 5 --seed 20260717 --model gpt-5.6-terra --provider console --run-id v0.1-first-50

`codex login status` only confirms that a credential is present; it does not
validate that the key is accepted by the API. If a diagnostic Harbor trial
reports `Incorrect API key provided`, refresh the credential interactively on
the Ubuntu host with `codex login --device-auth` (or securely pipe a valid key
to `codex login --with-api-key`), then rerun the diagnostic. Never commit or
paste a key into this repository, a result record, or a shell command log.
