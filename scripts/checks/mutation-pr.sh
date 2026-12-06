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

LCOV="target/coverage/python/lcov.info"
# GitHub's ubuntu runners have four cores and every worker runs the whole
# test suite, so cap the overlays at the core count.
MAX_WORKERS=4
# The PR's test command, run for the baseline and against every mutant:
# skip the gate-marked end-to-end tests, exactly like the pre-push gate's
# coverage run, and stop at the first failure to kill mutants cheaply.
TEST_COMMAND="python -m pytest -q -x -m 'not gate'"

if [ -z "$PYTHON" ]; then
    echo "[mutation-pr] no Python found; run 'pip install -e \".[dev]\"' in the repo root" >&2
    exit 1
fi
if [ -z "${MUTATOR:-}" ]; then
    for module in mutator crapper; do
        if ! "$PYTHON" -c "import $module" >/dev/null 2>&1; then
            echo "[mutation-pr] '$module' is missing; run 'pip install -e \".[dev]\"' in the repo root" >&2
            exit 1
        fi
    done
fi

echo "[mutation-pr] 1/2 test suite under coverage ($LCOV)"
if ! "$PYTHON" -m coverage run --source=src -m pytest -m "not gate"; then
    echo "[mutation-pr] the test suite failed; mutation cannot judge the PR" >&2
    exit 1
fi
if ! "$PYTHON" -m coverage lcov -o "$LCOV" >/dev/null; then
    echo "[mutation-pr] coverage could not write $LCOV" >&2
    exit 1
fi

echo "[mutation-pr] 2/2 mutator over the changed functions (--changed)"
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
