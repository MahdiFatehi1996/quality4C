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
# than the threshold. dryer has no failing exit code — it exits 0 whenever
# it reports — so the gate fails when its output reports any duplicate
# candidate (it only reports pairs at or above the threshold), and also
# when dryer exits nonzero: a dryer that died without a report checked
# nothing, and no evidence is no pass.
#
# The DRYER environment variable replaces the pinned dryer with a stub
# command for the script's own behavior tests, the way MUTATOR does for the
# mutation scripts.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT" || { echo "[quality] cannot enter repo root: $ROOT" >&2; exit 1; }
. "$ROOT/scripts/hooks/env.sh"
. "$ROOT/scripts/checks/common.sh"

CRAP_BELOW=10
CRAP_THRESHOLD=$((CRAP_BELOW - 1))
DUP_BELOW=0.8
MIN_LINES=8
MIN_NODES=100

require_modules quality coverage crapper dryer

run_coverage_phases quality "the quality gate did not run" -m "not gate"

echo "[quality] CRAP below $CRAP_BELOW (crapper --threshold $CRAP_THRESHOLD)"
if ! "$PYTHON" -m crapper --use-existing-coverage --threshold "$CRAP_THRESHOLD" --root . src; then
    echo "[quality] CRAP gate failed; split or cover the functions above until CRAP is below $CRAP_BELOW" >&2
    exit 1
fi

echo "[quality] duplication below $DUP_BELOW (dryer)"
DUP_ARGS=(--threshold "$DUP_BELOW" --min-lines "$MIN_LINES" --min-nodes "$MIN_NODES" src)
if [ -n "${DRYER:-}" ]; then
    # Test seam: run the stub instead of the pinned dryer, with the same
    # arguments dryer would receive.
    DUP_REPORT="$(bash -c "$DRYER" dryer "${DUP_ARGS[@]}" 2>&1)"
else
    DUP_REPORT="$("$PYTHON" -m dryer "${DUP_ARGS[@]}" 2>&1)"
fi
DUP_STATUS=$?
printf '%s\n' "$DUP_REPORT"
if [ "$DUP_STATUS" -ne 0 ]; then
    echo "[quality] duplication gate failed: dryer exited $DUP_STATUS instead of reporting; no report, no pass" >&2
    exit 1
fi
if printf '%s' "$DUP_REPORT" | grep -q "DUPLICATE"; then
    echo "[quality] duplication gate failed: dryer found the pairs above at or above $DUP_BELOW; deduplicate them" >&2
    exit 1
fi

echo "[quality] OK"
