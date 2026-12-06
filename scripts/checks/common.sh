# Shared setup for the check scripts (quality.sh, mutation-pr.sh,
# mutation-nightly.sh): the constants and phases the three gates run the
# same way, so each decision lives in one place. Source it after entering
# the repository root and sourcing scripts/hooks/env.sh.
# No shebang: this file is sourced, never executed.

# The single-LCOV report (ADR 0003): the test suite runs once under
# coverage.py, `coverage lcov` writes this file, and crapper and mutator
# read it back with --use-existing-coverage.
LCOV="target/coverage/python/lcov.info"

# GitHub's ubuntu runners have four cores and every mutator worker runs the
# whole test suite, so cap the worker overlays at the core count.
MAX_WORKERS=4

# The mutator's test command, run for the baseline and against every
# mutant: skip the gate-marked end-to-end tests, exactly like the coverage
# run of every check script, and stop at the first failure to kill mutants
# cheaply.
TEST_COMMAND="python -m pytest -q -x -m 'not gate'"

# Fail when the tools a check needs are absent: no evidence, no pass.
# $1 is the caller's log tag, the rest are the Python modules to import.
require_modules() {
    local tag="$1"
    shift
    if [ -z "$PYTHON" ]; then
        echo "[$tag] no Python found; run 'pip install -e \".[dev]\"' in the repo root" >&2
        exit 1
    fi
    local module
    for module in "$@"; do
        if ! "$PYTHON" -c "import $module" >/dev/null 2>&1; then
            echo "[$tag] '$module' is missing; run 'pip install -e \".[dev]\"' in the repo root" >&2
            exit 1
        fi
    done
}

# The coverage phase every gate shares: the suite under coverage.py, then
# the LCOV report. $1 is the caller's log tag, $2 the message tail used
# when the suite fails; the remaining arguments go to pytest.
run_coverage_phases() {
    local tag="$1" suite_tail="$2"
    shift 2
    echo "[$tag] test suite under coverage ($LCOV)"
    if ! "$PYTHON" -m coverage run --source=src -m pytest "$@"; then
        echo "[$tag] the test suite failed; $suite_tail" >&2
        exit 1
    fi
    echo "[$tag] LCOV report ($LCOV)"
    if ! "$PYTHON" -m coverage lcov -o "$LCOV" >/dev/null; then
        echo "[$tag] coverage could not write $LCOV" >&2
        exit 1
    fi
}
