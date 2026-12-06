#!/usr/bin/env bash
# Install the repository's git hooks.
#
# The hooks are the quality gate: the pre-commit hook runs the fast Python
# gate (ruff format --check, ruff check, mypy) before every commit. The
# hook script is the real gate and needs no framework, so it is installed
# as-is; .pre-commit-config.yaml only registers it for `pre-commit` users.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if ! git -C "$ROOT" rev-parse --git-dir >/dev/null 2>&1; then
    echo "[ERROR] $ROOT is not a Git worktree." >&2
    exit 1
fi

HOOKS_DIR="$(git -C "$ROOT" rev-parse --git-path hooks)"
mkdir -p "$HOOKS_DIR"

for HOOK in pre-commit; do
    SOURCE="$ROOT/scripts/hooks/$HOOK"
    TARGET="$HOOKS_DIR/$HOOK"

    if [ ! -f "$SOURCE" ]; then
        echo "[ERROR] $SOURCE is missing." >&2
        exit 1
    fi

    cp "$SOURCE" "$TARGET"
    chmod +x "$TARGET" 2>/dev/null || true
    echo "Installed $TARGET"
done
echo "The pre-commit hook now runs the Python gate before every commit."
