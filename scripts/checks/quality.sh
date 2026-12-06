#!/usr/bin/env bash
# quality.sh - Run the full-suite Python quality gate.
#
# The test suite runs once under coverage.py; `coverage lcov` then writes the
# single LCOV report, and crapper and dryer both read it with
# --use-existing-coverage, so coverage is produced exactly once and reused.
#
# The report goes to target/coverage/python/lcov.info. crapper looks existing
# coverage up under the project root's target/coverage/ tree (it globs
# target/coverage/**/lcov.info for every language), so this is the path it
# discovers by itself. --use-existing-coverage also skips crapper's own
# coverage bootstrap, which assumes a `python3` binary that Windows lacks.
#
# Gates (ADR 0003): CRAP below 10 and duplication below 0.8. crapper is run
# with --threshold 9 because it exits 2 when the worst CRAP score is higher
# than the threshold. dryer has no failing exit code, so the gate fails when
# its output reports any duplicate candidate — it only reports pairs at or
# above the threshold.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT" || { echo "[quality] cannot enter repo root: $ROOT" >&2; exit 1; }
. "$ROOT/scripts/hooks/env.sh"

CRAP_BELOW=10
CRAP_THRESHOLD=$((CRAP_BELOW - 1))
DUP_BELOW=0.8
MIN_LINES=8
MIN_NODES=100
LCOV="target/coverage/python/lcov.info"

if [ -z "$PYTHON" ]; then
    echo "[quality] no Python found; run 'pip install -e \".[dev]\"' in the repo root" >&2
    exit 1
fi
for module in coverage crapper dryer; do
    if ! "$PYTHON" -c "import $module" >/dev/null 2>&1; then
        echo "[quality] '$module' is missing; run 'pip install -e \".[dev]\"' in the repo root" >&2
        exit 1
    fi
done

echo "[quality] 1/3 test suite under coverage"
if ! "$PYTHON" -m coverage run --source=src -m pytest -m "not gate"; then
    echo "[quality] the test suite failed; the quality gate did not run" >&2
    exit 1
fi

echo "[quality] 2/3 LCOV report ($LCOV)"
if ! "$PYTHON" -m coverage lcov -o "$LCOV" >/dev/null; then
    echo "[quality] coverage could not write $LCOV" >&2
    exit 1
fi

echo "[quality] 3/3 CRAP below $CRAP_BELOW (crapper --threshold $CRAP_THRESHOLD)"
if ! "$PYTHON" -m crapper --use-existing-coverage --threshold "$CRAP_THRESHOLD" --root . src; then
    echo "[quality] CRAP gate failed; split or cover the functions above until CRAP is below $CRAP_BELOW" >&2
    exit 1
fi

echo "[quality] duplication below $DUP_BELOW (dryer)"
DUP_REPORT="$("$PYTHON" -m dryer --threshold "$DUP_BELOW" --min-lines "$MIN_LINES" \
    --min-nodes "$MIN_NODES" src 2>&1)"
printf '%s\n' "$DUP_REPORT"
if printf '%s' "$DUP_REPORT" | grep -q "DUPLICATE"; then
    echo "[quality] duplication gate failed: dryer found the pairs above at or above $DUP_BELOW; deduplicate them" >&2
    exit 1
fi

echo "[quality] OK"
