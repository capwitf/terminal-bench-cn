# Refactor into a frozen pnpm workspace and Turborepo

The repository in /work has apps/web, apps/admin, packages/ui, and packages/utils, but it is not a pnpm workspace.

Create pnpm-workspace.yaml for apps/* and packages/*. Make the root private, keep pnpm fixed at 9.15.4 and Turbo fixed at 2.3.3, and commit the updated pnpm lockfile. Give the four packages names @app/web, @app/admin, @app/ui, and @app/utils. Both applications must depend on the UI and utility packages through workspace:*. Add Turbo build and dev tasks: build caches dist/** and dev is uncached. The final install must work with frozen-lockfile and offline mode. Do not delete packages or fetch dependencies.
