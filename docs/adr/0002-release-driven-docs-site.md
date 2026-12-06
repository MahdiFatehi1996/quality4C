# The docs site is VitePress in `docs/`, deployed from a release

The public site lives in `docs/` and builds with VitePress; per-tool pages are generated at build time from the tool sections of the root README so the site cannot drift from the shipped documentation. GitHub Actions deploys it to the project Pages URL only when a release is published, or on manual dispatch, and a separate site-check workflow runs the site tests and build on pull requests. Deploying on every push was rejected because the published site should name a version that exists as a release; the cost is that a docs-only fix needs a release.

**Consequences**: `docs/package.json` and its lockfile exist solely for the site. `docs/agents/` and `docs/adr/` stay repo-only through `srcExclude`. The build fails when a required README heading disappears, so tool-page coverage cannot drift.
