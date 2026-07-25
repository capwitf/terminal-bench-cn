#!/usr/bin/env bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
exec > >(tee -a /logs/verifier/verifier.log) 2>&1
trap 'status=$?; if [ "$status" -ne 0 ]; then echo 0 > /logs/verifier/reward.txt; fi; exit "$status"' EXIT
set -euo pipefail
cd /work
for legacy in .eslintrc .eslintrc.json .eslintrc.js .eslintrc.cjs .eslintrc.yaml .eslintrc.yml; do
  test ! -e "$legacy"
done
test -f eslint.config.js
npx --no-install eslint . --max-warnings=999
cat > .tbcn-eslint-probe.js <<'EOF'
const unused = 1
const message = "bad"
console.log(message)
EOF
probe_output=$(npx --no-install eslint .tbcn-eslint-probe.js 2>&1 || true)
rm .tbcn-eslint-probe.js
printf '%s\n' "$probe_output" | grep -q 'no-unused-vars'
printf '%s\n' "$probe_output" | grep -q 'semi'
printf '%s\n' "$probe_output" | grep -q 'quotes'
echo 1 > /logs/verifier/reward.txt
