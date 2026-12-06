#!/usr/bin/env bash
# Install the repository's git hooks.
#
# The hooks are the quality gate: the pre-commit hook runs the fast Python
# gate (ruff format --check, ruff check, mypy) before every commit, and the
# pre-push hook runs the full-suite gate (pytest with coverage, crapper and
# dryer) before every push. The hook scripts are the real gates and need no
# framework, so they are installed as-is; .pre-commit-config.yaml registers
# those same scripts for `pre-commit` framework users.
set -u

ROOT="$(cd "${BASH_SOURCE[0]%/*}/.." && pwd)"

if ! git -C "$ROOT" rev-parse --git-dir >/dev/null 2>&1; then
    echo "[ERROR] $ROOT is not a Git worktree." >&2
    exit 1
fi

HOOKS_DIR="$(git -C "$ROOT" rev-parse --git-path hooks)"
mkdir -p "$HOOKS_DIR"

for HOOK in pre-commit pre-push; do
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
echo "The pre-commit hook now runs the Python gate before every commit, and"
echo "the pre-push hook runs the quality gate before every push."
