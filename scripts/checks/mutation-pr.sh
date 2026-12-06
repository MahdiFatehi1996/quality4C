#!/usr/bin/env bash
# mutation-pr.sh - Mutation gate for pull requests (CI-only).
#
# Runs the pinned upstream mutator in differential mode over what the PR
# changed. --changed selects the added and modified source files git status
# shows, and mutator mutates only the functions crapper recorded for those
# files, so EVERY survivor in mutator's output sits inside a function the PR
# touched: failing on mutator's exit 3 is the whole gate. Survivors in
# unchanged functions are not mutated here at all; the nightly ratchet
# (scripts/checks/mutation.py) owns those.
#
# Exit-code contract (mutator --help): 0 every executed mutant was killed or
# there was nothing to run, 2 the baseline tests failed, 3 at least one
# mutant survived. A survivor and a failed baseline are both red checks; a
# usage error (1) is a broken setup and also fails.
#
# Covered-site selection reuses the single-LCOV convention (ADR 0003): the
# test suite runs once under coverage.py, `coverage lcov` writes
# target/coverage/python/lcov.info, and --use-existing-coverage makes
# mutator read that report instead of producing coverage its own way.
# Sites the report marks as uncovered are not run; the CRAP gate already
# blocks pushes that leave functions untested, so every changed function
# that can carry a survivor is covered here.
#
# The real mutator builds its worker overlays through symlinks under
# target/mutation-workers: ubuntu runners can create them, Windows
# checkouts cannot, so this script has no local real-run requirement. The
# MUTATOR environment variable replaces the pinned mutator with a stub
# command for the script's own behavior tests.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT" || { echo "[mutation-pr] cannot enter repo root: $ROOT" >&2; exit 1; }
. "$ROOT/scripts/hooks/env.sh"
. "$ROOT/scripts/checks/common.sh"

if [ -z "${MUTATOR:-}" ]; then
    require_modules mutation-pr mutator crapper
fi

run_coverage_phases mutation-pr "mutation cannot judge the PR" -m "not gate"

echo "[mutation-pr] mutator over the changed functions (--changed)"
ARGS=(--changed --use-existing-coverage --test-command "$TEST_COMMAND" --max-workers "$MAX_WORKERS")
if [ -n "${MUTATOR:-}" ]; then
    # Test seam: run the stub instead of the pinned mutator, with the same
    # arguments mutator would receive.
    bash -c "$MUTATOR" mutator "${ARGS[@]}"
else
    "$PYTHON" -m mutator "${ARGS[@]}"
fi
CODE=$?

case "$CODE" in
    0)
        echo "[mutation-pr] OK - every mutant in the changed functions was killed"
        ;;
    2)
        echo "[mutation-pr] FAILED - mutator exit 2: the test suite failed on the unmutated baseline; fix the tests, then rerun" >&2
        exit 1
        ;;
    3)
        echo "[mutation-pr] FAILED - mutator exit 3: a mutant survived in a changed function; the surviving site is named in the output above. Add a test that kills it or fix the function" >&2
        exit 1
        ;;
    *)
        echo "[mutation-pr] FAILED - mutator exited $CODE; usage or environment error" >&2
        exit 1
        ;;
esac
