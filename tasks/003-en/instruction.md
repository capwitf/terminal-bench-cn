# Migrate ESLint 9 to a flat ESM configuration

The Node project in /work has type: module and a legacy .eslintrc.json. Migrate it to eslint.config.js for ESLint 9.

Remove every legacy .eslintrc variant. The final JavaScript must lint with no errors, while these rules remain genuinely active: no-unused-vars at warning level, semi as an always-required error, and quotes as a single-quote warning. Do not turn rules off or download packages; node_modules and the lockfile are already present.
