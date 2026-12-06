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
   `.github/workflows/site-check.yml`) to `main`.
2. Let the workflows run at least once — the next pull request does it (open a
   throwaway PR if none is pending).
3. Read the **actual check names** off that PR's Checks list (see below).
4. Then apply the provisioning steps.

## What each required check runs

| Check | Workflow | What it runs | Rough cost |
| --- | --- | --- | --- |
| `Gate` | `.github/workflows/gate.yml` | The repo's own check scripts: `scripts/checks/python-gate.sh` (ruff format --check, ruff check, mypy, comment ratchet) and the test suite. | ~2 minutes |
| `Site check` | `.github/workflows/site-check.yml` | The docs site's own checks in `docs/`: `npm test` (the node tests of the site scripts) and `npm run build` (VitePress plus the post-build check). | ~1–2 minutes |

`Gate` runs on pull requests and pushes to `main` — on pushes to `main` its
check names appear on main's own runs as well. `Site check` runs on pull requests and pushes to
`main` when a paths filter matches — the pull request touches `docs/**` or
`README.md`, or the workflow file itself changed.

### Match the observed check names, not this page's guess

GitHub exposes a workflow's check name as the workflow name (`Gate`,
`Site check`) or as `<workflow> / <job>` (`Gate / Quality gate`), depending on
how the run was triggered and how the jobs are named. **Do not trust the examples above or this page — select the
names you actually see** in a recent pull request's Checks tab; the required
checks field autocompletes from observed names. If the name you expect does not
appear, either the workflow has not run yet (go back to rollout order) or it
was renamed.

## Applied 2026-12-06

The flip was done through the branch-protection API on `main`, with the names
observed on PR #11's checks — the **job** names, as the warning above predicts:

| Setting | Value |
| --- | --- |
| Required checks | `Quality gate`, `Build docs site` |
| Required approvals | none (see the record below) |
| Include administrators | on (see the record below) |
| Force pushes / deletions | off |
| Linear history | not required |

### Record: direct push restricted (2026-12-06, same day as the flip)

The original flip left "Include administrators" off on purpose: the admin
bypass let the maintainer merge their own PRs without a second approval.
Later the same day the maintainer ordered direct push restricted for
everyone, and the rule was re-applied through the API with
`enforce_admins: true`. Two settings changed together:

- **Include administrators: on.** The maintainer can no longer push to
  `main` or merge around the required checks. A direct push now fails with
  `GH006: Protected branch update failed` (verified with a throwaway push).
- **Required approvals: removed.** With administrators included, the
  original "1 approval" would have made the maintainer's own PRs
  unmergeable — nobody can approve their own PR — and locked all merges.
  The status checks are the gate instead.

The maintainer can still merge their own green PR: a PR merge is not a
direct push, and no approval is required.

Future name changes: renaming a workflow or its job changes the observed check
name — update the required checks here and in the same PR, per the maintenance
note below.

## Provisioning steps (GitHub UI)

Open the repository on github.com/MahdiFatehi1996/quality4C →

**Settings → Branches → Add branch protection rule** → **Branch name
pattern**: `main`.

1. **Require a pull request before merging** — enabled. Nobody lands changes
   by pushing directly to `main`; every change goes through a PR.
2. **Require status checks to pass before merging** — enabled. In the search
   box, type `Gate` and `Site check` and select exactly the names observed
   on a recent PR (see above).
3. **Tick "Include administrators"** — the PR rule and the required checks
   bind the maintainer too: direct push to `main` is blocked for everyone,
   and merges happen through green PRs (the record below).
4. Leave **Require approvals** off — the checks are the gate; a required
   approval cannot be self-served on a solo repo.
5. Leave **Require linear history** and **Require signed commits** unticked —
   neither has been decided (see the ADRs). Leave every other option at its
   default.

Create the rule, then verify on the next pull request: the merge button stays
blocked until both checks are green, while the maintainer can still merge
their own green PR.

## Site check is part of the flip

`Site check` (`.github/workflows/site-check.yml`) now exists and is required
alongside `Gate`: a pull request that breaks the docs
site's tests or build must not merge either. It runs on **every** pull
request, with no paths filter: GitHub holds a required check that has not
run, so a pull request that touched nothing the old filter matched (a
release-please PR changes only `CHANGELOG.md` and version files) would never
report the check and the merge button would stay blocked with an "Expected"
entry. The paths filter remains on pushes to `main` only.

The rollout precondition still applies in full: the workflow must have run
green on `main` at least once before the flip, so its observed check name
can be selected in step 2.

## Maintenance

- The `Gate` workflow's header comment states that its name is a contract with
  this page: renaming the `Gate` workflow (or its job) changes the check
  names GitHub reports. Update the required checks in
  Settings and this page in the same PR, and verify once green on `main`.
- Any new workflow whose check must block merges gets added to step 2 here,
  after it has run green on `main` at least once.
- Including administrators (no admin bypass) is a recorded decision — the
  record above. Reverting to an admin bypass is a maintainer decision to be
  recorded on this page.
