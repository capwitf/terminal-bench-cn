#!/usr/bin/env bash
set -euo pipefail
cd /work
rm -f .eslintrc .eslintrc.json .eslintrc.js .eslintrc.cjs .eslintrc.yaml .eslintrc.yml
cat > eslint.config.js <<'EOF'
export default [
  {
    files: ["**/*.js"],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: "module",
      globals: { console: "readonly" },
    },
    rules: {
      "no-unused-vars": "warn",
      semi: ["error", "always"],
      quotes: ["warn", "single"],
    },
  },
];
EOF
cat > src/index.js <<'EOF'
const greeting = 'hello';
console.log(greeting);
EOF
