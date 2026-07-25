#!/usr/bin/env bash
set -euo pipefail
cd /work
cat > package.json <<'EOF'
{
  "name": "task-005-root",
  "version": "0.0.1",
  "private": true,
  "packageManager": "pnpm@9.15.4",
  "scripts": {
    "build": "turbo run build",
    "dev": "turbo run dev"
  },
  "devDependencies": {
    "turbo": "2.3.3"
  }
}
EOF
cat > pnpm-workspace.yaml <<'EOF'
packages:
  - apps/*
  - packages/*
EOF
cat > turbo.json <<'EOF'
{
  "$schema": "https://turbo.build/schema.json",
  "tasks": {
    "build": {
      "outputs": ["dist/**"]
    },
    "dev": {
      "cache": false,
      "persistent": true
    }
  }
}
EOF
cat > apps/web/package.json <<'EOF'
{
  "name": "@app/web",
  "version": "0.0.1",
  "dependencies": {
    "@app/ui": "workspace:*",
    "@app/utils": "workspace:*"
  },
  "scripts": { "build": "mkdir -p dist && echo web > dist/output.txt", "dev": "echo web" }
}
EOF
cat > apps/admin/package.json <<'EOF'
{
  "name": "@app/admin",
  "version": "0.0.1",
  "dependencies": {
    "@app/ui": "workspace:*",
    "@app/utils": "workspace:*"
  },
  "scripts": { "build": "mkdir -p dist && echo admin > dist/output.txt", "dev": "echo admin" }
}
EOF
cat > packages/ui/package.json <<'EOF'
{
  "name": "@app/ui",
  "version": "0.0.1",
  "scripts": { "build": "mkdir -p dist && echo ui > dist/output.txt", "dev": "echo ui" }
}
EOF
cat > packages/utils/package.json <<'EOF'
{
  "name": "@app/utils",
  "version": "0.0.1",
  "scripts": { "build": "mkdir -p dist && echo utils > dist/output.txt", "dev": "echo utils" }
}
EOF
node - <<'NODE'
const fs = require("fs");
const workspaceImporters = `
  apps/admin:
    dependencies:
      '@app/ui':
        specifier: workspace:*
        version: link:../../packages/ui
      '@app/utils':
        specifier: workspace:*
        version: link:../../packages/utils

  apps/web:
    dependencies:
      '@app/ui':
        specifier: workspace:*
        version: link:../../packages/ui
      '@app/utils':
        specifier: workspace:*
        version: link:../../packages/utils

  packages/ui: {}

  packages/utils: {}
`;
let text = fs.readFileSync("pnpm-lock.yaml", "utf8");
if (!text.includes("  apps/admin:\n")) {
  text = text.replace("\npackages:\n", `\n${workspaceImporters}\npackages:\n`);
}
fs.writeFileSync("pnpm-lock.yaml", text);
NODE
