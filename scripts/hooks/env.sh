# Shared environment bootstrap for the git hooks and the check scripts.
#
# Sourced after the caller has entered the repository root. Picks the Python
# interpreter (the project venv first, then PATH) and exports PYTHON, RUFF
# and MYPY for the check scripts, so the fast gate and the later pre-push
# checks run the same tools.
# No shebang: this file is sourced, never executed.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

# The development environment lives in the repository root:
#   pip install -e ".[dev]"
VENV_BIN=""
if [ -x "$ROOT/.venv/Scripts/python.exe" ]; then
    VENV_BIN="$ROOT/.venv/Scripts"
elif [ -x "$ROOT/.venv/bin/python" ]; then
    VENV_BIN="$ROOT/.venv/bin"
fi

if [ -n "$VENV_BIN" ]; then
    PYTHON="$VENV_BIN/python.exe"
    [ -x "$PYTHON" ] || PYTHON="$VENV_BIN/python"
elif command -v python >/dev/null 2>&1; then
    PYTHON="$(command -v python)"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON="$(command -v python3)"
else
    PYTHON=""
fi
export PYTHON

# ruff and mypy come from the same environment as PYTHON.
RUFF=""
MYPY=""
if [ -n "$VENV_BIN" ]; then
    if [ -x "$VENV_BIN/ruff.exe" ]; then
        RUFF="$VENV_BIN/ruff.exe"
    elif [ -x "$VENV_BIN/ruff" ]; then
        RUFF="$VENV_BIN/ruff"
    fi
    if [ -x "$VENV_BIN/mypy.exe" ]; then
        MYPY="$VENV_BIN/mypy.exe"
    elif [ -x "$VENV_BIN/mypy" ]; then
        MYPY="$VENV_BIN/mypy"
    fi
fi
if [ -z "$RUFF" ] && command -v ruff >/dev/null 2>&1; then
    RUFF="$(command -v ruff)"
fi
if [ -z "$MYPY" ] && command -v mypy >/dev/null 2>&1; then
    MYPY="$(command -v mypy)"
fi
export RUFF MYPY
