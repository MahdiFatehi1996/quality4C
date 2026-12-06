---
name: delete-comment
description: Audit quality4C's comments against the earn-your-place rule and enforce it with the repo's comment ratchet.
disable-model-invocation: true
---

# Perfect comments (quality4C snapshot)

A comment earns its place only when it carries information the code cannot.

## 1. Scope

Default: the whole repository, on the current branch, from the repo root (`E:/software projects/projects/quality4C` or a worktree of it).

Exclusions (stated, not re-derived): `tests/fixtures/` (data), `.venv/`, `target/`, `node_modules/`, `.metrics/`, `scripts/checks/comment-inventory.txt` (the ratchet's own data file), and markdown prose (`*.md` — ADRs, GLOSSARY, README, docs pages are documents, not code comments).

## 2. Inventory and classify

Extract comments and assign each exactly one category:

- **Tautology**: restates what the code already says → delete.
- **Excuse**: explains away a hack → delete + file an issue on the tracker (GitHub Issues via `gh`, per `docs/agents/issue-tracker.md`).
- **Stale**: describes something that no longer exists → fix or delete.
- **Decision record**: a non-obvious durable decision → keep; encode in a test/type/lint where possible; ADR (docs/adr/, format per existing ADRs) only when durable and cross-cutting.
- **Contract**: an external constraint that is still true (a tool's exit-code contract, a documented test seam, a stable workflow name another system requires, license headers) → keep, with a reason in the inventory row.

Extraction forms this run used: `#` in .py (tokenized), .sh, .toml, .yml/.yaml; line `//` and `/* */` blocks in .mjs/.mts/.ts/.js and .vue scripts; `<!-- -->` in .vue; `/* */` in .css. Only comments that start a line are detected in the brace languages.

## 3. Enforce

The ratchet is `scripts/checks/comment-ratchet.py` with the reviewed allowlist `scripts/checks/comment-inventory.txt` (rows: `file<TAB>sha1<TAB>category[<TAB>reason]`).

- Check: `python scripts/checks/comment-ratchet.py` — fails on a live comment with no row and on a row whose comment is gone.
- Regenerate after review: `python scripts/checks/comment-ratchet.py --update`, then edit the new `pending` rows to `decision` or `contract` (contracts need a reason).
- Wired as stage `4/4` of `scripts/checks/python-gate.sh`, which runs in the pre-commit hook and in CI (`Gate` workflow).

Behavior tests live in `tests/test_comment_ratchet.py`.

## 4. Verify

Run `bash scripts/checks/python-gate.sh` (expect `[python-gate] OK`) and `python -m pytest -q -m "not gate"` from the repo root. The gate self-test `test_this_repository_passes_the_full_gate` exercises the full quality.sh path.
