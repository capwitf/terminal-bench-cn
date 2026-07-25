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
RUN pip install --no-cache-dir Django==5.1.5
WORKDIR /work
RUN django-admin startproject blog . \
    && python manage.py startapp core \
    && python manage.py startapp articles \
    && python manage.py startapp comments \
    && python -c "from pathlib import Path; p = Path('blog/settings.py'); s = p.read_text(); p.write_text(s.replace('INSTALLED_APPS = [', \"INSTALLED_APPS = [\\n    'core',\\n    'articles',\\n    'comments',\"))"
RUN printf '%s\n' 'from django.db import models' > core/models.py
RUN printf '%s\n' 'from django.db import models' '' '' 'class Article(models.Model):' '    title = models.CharField(max_length=200)' '    body = models.TextField()' > articles/models.py
RUN printf '%s\n' 'from django.db import models' '' '' 'class Comment(models.Model):' '    article_id = models.IntegerField()' '    body = models.TextField()' > comments/models.py
CMD ["bash"]
