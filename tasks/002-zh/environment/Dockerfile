FROM node:22.14.0-bookworm-slim@sha256:1c18d9ab3af4585870b92e4dbc5cac5a0dc77dd13df1a5905cea89fc720eb05b AS codex
RUN npm install --global --include=optional @openai/codex@0.139.0

FROM python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c
COPY --from=codex /usr/local /usr/local
RUN apt-get update && apt-get install --yes --no-install-recommends ca-certificates curl ripgrep \
    && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /opt/tbcn-agent-bootstrap \
    && printf '%s\n' '#!/bin/sh' 'set -eu' 'mkdir -p "${NVM_DIR:-$HOME/.nvm}"' 'printf "%s\\n" "nvm() { return 0; }" > "${NVM_DIR:-$HOME/.nvm}/nvm.sh"' > /opt/tbcn-agent-bootstrap/nvm-install.sh \
    && printf '%s\n' '#!/bin/sh' 'if [ "$1" = "-o-" ] && [ "$2" = "https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.2/install.sh" ]; then' '  cat /opt/tbcn-agent-bootstrap/nvm-install.sh' '  exit 0' 'fi' 'exec /usr/bin/curl "$@"' > /opt/tbcn-agent-bootstrap/curl \
    && printf '%s\n' '#!/bin/sh' 'if [ "$1" = "install" ] && [ "$2" = "-g" ] && [ "$3" = "@openai/codex@0.139.0" ]; then' '  exit 0' 'fi' 'exec /usr/local/bin/npm-real "$@"' > /opt/tbcn-agent-bootstrap/npm \
    && chmod 0755 /opt/tbcn-agent-bootstrap/curl /opt/tbcn-agent-bootstrap/npm \
    && mv /usr/local/bin/npm /usr/local/bin/npm-real \
    && cp /opt/tbcn-agent-bootstrap/curl /usr/local/bin/curl \
    && cp /opt/tbcn-agent-bootstrap/npm /usr/local/bin/npm
ENV PATH=/opt/tbcn-agent-bootstrap:$PATH
RUN pip install --no-cache-dir pytest==8.3.3
WORKDIR /work
RUN mkdir -p src/lib \
    && printf '\357\273\277' > src/lib/handlers.py \
    && printf '%s\n' '"""Tiny example module."""' '' 'def handle(msg: str) -> str:' '    return {"ping": "pong"}.get(msg, "unknown")' >> src/lib/handlers.py \
    && touch src/lib/__init__.py
CMD ["bash"]
