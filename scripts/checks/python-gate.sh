#!/usr/bin/env bash
# The fast Python gate: ruff format --check, ruff check and mypy over every
# Python file git tracks. This is the whole pre-commit stage; the slower
# checks run in the pre-push hook. Any failing stage blocks the commit;
# fix the cause instead of bypassing it.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT" || { echo "[python-gate] cannot enter repo root: $ROOT" >&2; exit 1; }
. "$ROOT/scripts/hooks/env.sh"

for tool in "$PYTHON" "$RUFF" "$MYPY"; do
    if [ -z "$tool" ]; then
        echo "[python-gate] missing tool; run 'pip install -e \".[dev]\"' in the repo root" >&2
        exit 1
    fi
done

# Only what git tracks: the shipped packages, their tests and this repo's
# own scripts. Untracked scratch files must never block a commit.
if [ -z "$(git ls-files '*.py')" ]; then
    echo "[python-gate] no tracked Python files; nothing to check"
    exit 0
fi
mapfile -d '' FILES < <(git ls-files -z '*.py')

FAIL=0

echo "[python-gate] 1/3 ruff format --check"
if ! "$RUFF" format --check --config pyproject.toml "${FILES[@]}"; then
    echo "[python-gate] format check failed; run 'ruff format' on the files above" >&2
    FAIL=1
fi

echo "[python-gate] 2/3 ruff check"
if ! "$RUFF" check --config pyproject.toml "${FILES[@]}"; then
    echo "[python-gate] lint failed; fix the rule violations above" >&2
    FAIL=1
fi

echo "[python-gate] 3/3 mypy"
# One run per project so same-named test modules (tests/test_cli.py exists
# in several packages) keep unique module names. Scopes end in *.py: the
# root tests/ directory also carries non-Python fixtures.
for SCOPE in "crap4C/src/*.py crap4C/tests/*.py" "dry4C/src/*.py dry4C/tests/*.py" "mutate4C/src/*.py mutate4C/tests/*.py" "tests/*.py" "scripts/*.py"; do
    mapfile -d '' SCOPE_FILES < <(git ls-files -z -- $SCOPE)
    if [ ${#SCOPE_FILES[@]} -eq 0 ] ||
        { [ ${#SCOPE_FILES[@]} -eq 1 ] && [ -z "${SCOPE_FILES[0]}" ]; }; then
        continue
    fi
    if ! "$MYPY" --config-file pyproject.toml "${SCOPE_FILES[@]}"; then
        echo "[python-gate] type check failed in $SCOPE" >&2
        FAIL=1
    fi
done

if [ "$FAIL" -ne 0 ]; then
    echo "[python-gate] FAILED - commit blocked." >&2
    exit 1
fi
echo "[python-gate] OK"
