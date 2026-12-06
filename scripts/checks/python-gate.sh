#!/usr/bin/env bash
# The fast Python gate: ruff format --check, ruff check and mypy over every
# Python file git tracks. This is the whole pre-commit stage; the slower
# checks run in the pre-push hook. Any failing stage blocks the commit;
# fix the cause instead of bypassing it.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT" || { echo "[python-gate] cannot enter repo root: $ROOT" >&2; exit 1; }
. "$ROOT/scripts/hooks/env.sh"

# Name the absent tool, like the later gates name a missing Python module:
# a message that does not say which one sends the contributor hunting.
for tool in PYTHON RUFF MYPY; do
    if [ -z "${!tool}" ]; then
        echo "[python-gate] $tool is missing; run 'pip install -e \".[dev]\"' in the repo root" >&2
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
# One run per top-level directory: same-named test modules in different
# packages keep unique module names within a run, every tracked Python
# file is covered (root-level loose files get their own run), and the
# root tests/ directory's non-Python fixtures are filtered out.
for TOP in $(git ls-files '*.py' | cut -d/ -f1 | sort -u); do
    SCOPE_FILES=()
    while IFS= read -r -d '' FILE; do
        [ "$FILE" = "${FILE%.py}" ] || SCOPE_FILES+=("$FILE")
    done < <(git ls-files -z -- "$TOP")
    if [ ${#SCOPE_FILES[@]} -eq 0 ]; then
        continue
    fi
    if ! "$MYPY" --config-file pyproject.toml "${SCOPE_FILES[@]}"; then
        echo "[python-gate] type check failed in $TOP" >&2
        FAIL=1
    fi
done

if [ "$FAIL" -ne 0 ]; then
    echo "[python-gate] FAILED - commit blocked." >&2
    exit 1
fi
echo "[python-gate] OK"
