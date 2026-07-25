FROM node:22.14.0-bookworm-slim@sha256:1c18d9ab3af4585870b92e4dbc5cac5a0dc77dd13df1a5905cea89fc720eb05b
RUN npm install --global --include=optional @openai/codex@0.139.0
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
WORKDIR /work
COPY seed/package.json seed/package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
RUN printf '%s\n' \
    '{' \
    '  "env": { "es2022": true, "node": true },' \
    '  "rules": {' \
    '    "no-unused-vars": "warn",' \
    '    "semi": ["error", "always"],' \
    '    "quotes": ["warn", "single"]' \
    '  }' \
    '}' > .eslintrc.json \
    && mkdir -p src \
    && printf '%s\n' 'const greeting = "hello"' 'const unused = 42;' 'console.log(greeting);' > src/index.js
CMD ["bash"]
