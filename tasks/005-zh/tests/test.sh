#!/usr/bin/env bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
exec > >(tee -a /logs/verifier/verifier.log) 2>&1
trap 'status=$?; if [ "$status" -ne 0 ]; then echo 0 > /logs/verifier/reward.txt; fi; exit "$status"' EXIT
set -euo pipefail
cd /work
test -f pnpm-workspace.yaml
test -f pnpm-lock.yaml
test -f turbo.json
grep -q 'apps/\*' pnpm-workspace.yaml
grep -q 'packages/\*' pnpm-workspace.yaml
node - <<'PY'
const fs = require("fs");
const root = JSON.parse(fs.readFileSync("package.json"));
if (!root.private || root.packageManager !== "pnpm@9.15.4" || root.devDependencies.turbo !== "2.3.3") process.exit(1);
const names = {
  "apps/web/package.json": "@app/web",
  "apps/admin/package.json": "@app/admin",
  "packages/ui/package.json": "@app/ui",
  "packages/utils/package.json": "@app/utils",
};
for (const [file, name] of Object.entries(names)) {
  if (JSON.parse(fs.readFileSync(file)).name !== name) process.exit(1);
}
for (const file of ["apps/web/package.json", "apps/admin/package.json"]) {
  const deps = JSON.parse(fs.readFileSync(file)).dependencies;
  if (deps["@app/ui"] !== "workspace:*" || deps["@app/utils"] !== "workspace:*") process.exit(1);
}
const turbo = JSON.parse(fs.readFileSync("turbo.json"));
if (turbo.tasks.build.outputs.join() !== "dist/**" || turbo.tasks.dev.cache !== false) process.exit(1);
PY
for package in apps/web apps/admin packages/ui packages/utils; do
  test -f "$package/package.json"
done
pnpm install --frozen-lockfile --offline --store-dir /pnpm-store
pnpm --workspace-root turbo run build --dry-run=json | grep -q '"command"'
echo 1 > /logs/verifier/reward.txt
