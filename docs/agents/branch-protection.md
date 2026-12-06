# Branch protection for `main`: maintainer provisioning

Enabling branch protection on `main` is a one-time GitHub **settings** action,
performed by the maintainer at PR-merge time — it is not part of any code
change. This page is the foolproof checklist for that flip. It lives under
`docs/agents/` and stays repository-only (ADR 0002: `srcExclude` keeps it off
the docs site).

## Rollout order

Do the flip **only after** the CI workflows exist on `main` and have run green
at least once there. Branch protection's required-check picker autocompletes
from check runs GitHub has actually seen: a check name that has never run on
this repo cannot be selected. So:

1. Merge the PR that adds the workflows (`.github/workflows/gate.yml`,
   `.github/workflows/mutation-pr.yml`,
   `.github/workflows/site-check.yml`) to `main`.
2. Let the workflows run at least once — the next pull request does it (open a
   throwaway PR if none is pending).
3. Read the **actual check names** off that PR's Checks list (see below).
4. Then apply the provisioning steps.

## What each required check runs

| Check | Workflow | What it runs | Rough cost |
| --- | --- | --- | --- |
| `Gate` | `.github/workflows/gate.yml` | The repo's own check scripts: `scripts/checks/python-gate.sh` (ruff format --check, ruff check, mypy) and `scripts/checks/quality.sh` (test suite under coverage, crapper CRAP < 10, dryer duplication < 0.8). | ~2 minutes |
| `Mutation (PR)` | `.github/workflows/mutation-pr.yml` → `scripts/checks/mutation-pr.sh` | The pinned upstream mutator with `--changed` over the PR's added and modified Python files; red when tests pass with mutants alive in functions the PR touched (ADR 0003). | Minutes to tens of minutes, depending on how many functions the PR changes |
| `Site check` | `.github/workflows/site-check.yml` | The docs site's own checks in `docs/`: `npm test` (the node tests of the site scripts) and `npm run build` (VitePress plus the post-build check). | ~1–2 minutes |

`Gate` runs on pull requests and pushes to `main`; `Mutation (PR)` runs on pull
requests only. `Gate` also runs on pushes to `main`, so the check names appear
on main's own runs as well. `Site check` runs on pull requests and pushes to
`main` when a paths filter matches — the pull request touches `docs/**` or
`README.md`, or the workflow file itself changed.

### Match the observed check names, not this page's guess

GitHub exposes a workflow's check name as the workflow name (`Gate`,
`Mutation (PR)`) or as `<workflow> / <job>` (`Gate / Quality gate`,
`Mutation (PR) / mutate`), depending on how the run was triggered and how the
jobs are named. **Do not trust the examples above or this page — select the
names you actually see** in a recent pull request's Checks tab; the required
checks field autocompletes from observed names. If the name you expect does not
appear, either the workflow has not run yet (go back to rollout order) or it
was renamed.

## Applied 2026-12-06

The flip was done through the branch-protection API on `main`, with the names
observed on PR #11's checks — the **job** names, as the warning above predicts:

| Setting | Value |
| --- | --- |
| Required checks | `Quality gate`, `Build docs site`, `mutate` |
| Required approvals | 1 |
| Include administrators | off (admin bypass is deliberate) |
| Force pushes / deletions | off |
| Linear history | not required |

Future name changes: renaming a workflow or its job changes the observed check
name — update the required checks here and in the same PR, per the maintenance
note below.

## Provisioning steps (GitHub UI)

Open the repository on github.com/MahdiFatehi1996/quality4C →

**Settings → Branches → Add branch protection rule** → **Branch name
pattern**: `main`.

1. **Require a pull request before merging** — enabled. Nobody lands changes
   by pushing directly to `main`; every change goes through a PR.
2. **Require approvals** — `1`.
3. **Require status checks to pass before merging** — enabled. In the search
   box, type `Gate`, `Mutation (PR)` and `Site check` and select exactly the
   names observed on a recent PR (see above).
4. **Do not tick "Include administrators"** — the admin bypass is
   **deliberate**: the maintainer merges their own PRs once the checks are
   green, and the bypass lets them do that without a second approval.
   Contributors are unaffected: they cannot merge a red or unreviewed PR, and
   they cannot push to `main` at all.
5. Leave **Require linear history** and **Require signed commits** unticked —
   neither has been decided (see the ADRs). Leave every other option at its
   default.

Create the rule, then verify on the next pull request: the merge button stays
blocked until all three checks are green and one approval is present, while
the maintainer can still merge their own green PR.

## Site check is part of the flip

`Site check` (`.github/workflows/site-check.yml`) now exists and is required
alongside `Gate` and `Mutation (PR)`: a pull request that breaks the docs
site's tests or build must not merge either. Its paths filter means it runs
only when the pull request touches the site's inputs (`docs/**`,
`README.md`, the workflow file); a pull request that touches nothing the
filter matches never reports the check, and GitHub holds a required check
that has not run — the merge button stays blocked with an "Expected" entry.
If that becomes a problem for code-only pull requests, the fix is in
`site-check.yml` (a job that reports success when the filter does not
match), not here.

The rollout precondition still applies in full: the workflow must have run
green on `main` at least once before the flip, so its observed check name
can be selected in step 3.

## Maintenance

- The `Gate` workflow's header comment states that its name is a contract with
  this page: renaming the `Gate` or `Mutation (PR)` workflow (or their jobs)
  changes the check names GitHub reports. Update the required checks in
  Settings and this page in the same PR, and verify once green on `main`.
- Any new workflow whose check must block merges gets added to step 3 here,
  after it has run green on `main` at least once.
- The admin bypass in step 4 is a recorded decision, not an oversight. Changing
  it (for example, requiring the rule to bind admins too) is a maintainer
  decision to be recorded on this page.
