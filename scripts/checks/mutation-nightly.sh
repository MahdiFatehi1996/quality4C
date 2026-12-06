#!/usr/bin/env bash
# mutation-nightly.sh - Full mutation pass, gated through the survivor ratchet.
#
# The nightly run re-executes every covered mutation site (--mutate-all), not
# just the survivors and rewritten functions the default differential run
# picks once a snapshot exists. The mutator seeds snapshots from
# .metrics/mutate when present, but a --mutate-all run needs no prior
# snapshots, so the CI workflow regenerates them every night and caches
# nothing; the ratchet reads the fresh snapshots this run wrote.
#
# Coverage follows the quality.sh pattern: the suite runs once under
# coverage.py, `coverage lcov` writes the single LCOV report, and the mutator
# reads it with --use-existing-coverage.
#
# Mutator exit codes: 0 every executed mutant was killed (or nothing ran), 3
# at least one mutant survived. Survivors are the thing the ratchet measures,
# so 3 is accepted and handed over; 2 (the baseline test run failed) and any
# other code fail here. Nightly, unlike the PR gate, exit 3 is the expected
# outcome: the ratchet, not the mutator, is the gate. The real mutator builds
# its worker overlays through symlinks under target/mutation-workers: ubuntu
# runners can create them, Windows checkouts cannot, so this script has no
# local real-run requirement. The MUTATOR environment variable replaces the
# pinned mutator with a stub command for the script's own behavior tests,
# exactly as mutation-pr.sh does.
#
# Modes:
#   (default)  gate: fail when the survivors exceed the committed baseline
#              (scripts/checks/mutation-baseline.txt, read by the aggregator).
#              A missing baseline file fails here, before the expensive run;
#              a file without a count fails in the aggregator.
#   --measure  measure-only: print the survivor count and exit 0 without
#              gating. The first run that produces the baseline is a
#              deliberate measurement, not a gate.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT" || { echo "[mutation-nightly] cannot enter repo root: $ROOT" >&2; exit 1; }
. "$ROOT/scripts/hooks/env.sh"

BASELINE="scripts/checks/mutation-baseline.txt"
LCOV="target/coverage/python/lcov.info"
AGGREGATOR="scripts/checks/mutation.py"
# GitHub's ubuntu runners have four cores and every worker runs the whole
# test suite, so cap the overlays at the core count.
MAX_WORKERS=4
TEST_COMMAND="python -m pytest -q -x -m 'not gate'"
MODE=gate
[ "${1:-}" = "--measure" ] && MODE=measure

if [ -z "$PYTHON" ]; then
    echo "[mutation-nightly] no Python found; run 'pip install -e \".[dev]\"' in the repo root" >&2
    exit 1
fi
if [ -z "${MUTATOR:-}" ]; then
    for module in coverage crapper mutator; do
        if ! "$PYTHON" -c "import $module" >/dev/null 2>&1; then
            echo "[mutation-nightly] '$module' is missing; run 'pip install -e \".[dev]\"' in the repo root" >&2
            exit 1
        fi
    done
fi

if [ "$MODE" = gate ] && [ ! -f "$BASELINE" ]; then
    echo "[mutation-nightly] no committed baseline at $ROOT/$BASELINE; run this script" >&2
    echo "[mutation-nightly] with --measure, then commit the measured survivor count into $BASELINE" >&2
    exit 2
fi

echo "[mutation-nightly] 1/3 test suite under coverage"
if ! "$PYTHON" -m coverage run --source=src -m pytest -q -x -m "not gate"; then
    echo "[mutation-nightly] the test suite failed; the mutation run did not start" >&2
    exit 1
fi

echo "[mutation-nightly] 2/3 LCOV report ($LCOV)"
if ! "$PYTHON" -m coverage lcov -o "$LCOV" >/dev/null; then
    echo "[mutation-nightly] coverage could not write $LCOV" >&2
    exit 1
fi

echo "[mutation-nightly] 3/3 full mutation pass (--mutate-all)"
ARGS=(--mutate-all --use-existing-coverage --test-command "$TEST_COMMAND" --max-workers "$MAX_WORKERS")
if [ -n "${MUTATOR:-}" ]; then
    # Test seam: run the stub instead of the pinned mutator, with the same
    # arguments mutator would receive.
    bash -c "$MUTATOR" mutator "${ARGS[@]}"
else
    "$PYTHON" -m mutator "${ARGS[@]}"
fi
MUTATOR_CODE=$?
if [ "$MUTATOR_CODE" != 0 ] && [ "$MUTATOR_CODE" != 3 ]; then
    echo "[mutation-nightly] the mutator failed with exit code $MUTATOR_CODE (2: the baseline test run failed)" >&2
    exit "$MUTATOR_CODE"
fi

echo "[mutation-nightly] survivor ratchet"
if [ "$MODE" = measure ]; then
    echo "[mutation-nightly] measure-only: commit the TOTAL survived count above into $BASELINE"
    "$PYTHON" "$AGGREGATOR" --report-only
    exit $?
fi
"$PYTHON" "$AGGREGATOR" --baseline-file "$BASELINE"
