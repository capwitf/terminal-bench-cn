FROM node:22.14.0-bookworm-slim@sha256:1c18d9ab3af4585870b92e4dbc5cac5a0dc77dd13df1a5905cea89fc720eb05b AS codex
RUN npm install --global --include=optional @openai/codex@0.139.0

FROM python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c
COPY --from=codex /usr/local /usr/local
RUN apt-get update && apt-get install --yes --no-install-recommends ca-certificates curl git ripgrep \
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
RUN pip install --no-cache-dir ruff==0.6.9 black==24.10.0 pre-commit==4.0.1
WORKDIR /work
RUN git init --initial-branch main /work \
    && git -C /work config user.email task@example.invalid \
    && git -C /work config user.name task \
    && mkdir -p src/app \
    && printf '%s\n' '[project]' 'name = "task-001-app"' 'version = "0.0.1"' 'requires-python = ">=3.12"' '' '[build-system]' 'requires = ["setuptools==75.1.0"]' 'build-backend = "setuptools.build_meta"' > pyproject.toml \
    && printf '%s\n' 'def add(a:int,b:int)->int :' '    return a+b' '' '' 'class   Foo :' '    def  bar(self) :' '        x=  1+2' '        return x' > src/app/__init__.py
CMD ["bash"]
