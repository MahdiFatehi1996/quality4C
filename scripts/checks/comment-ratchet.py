#!/usr/bin/env python3
"""Comment ratchet: every comment in the tree must have a reviewed row.

Usage:
    scripts/checks/comment-ratchet.py [--root DIR]
    scripts/checks/comment-ratchet.py --update [--root DIR]

The inventory (scripts/checks/comment-inventory.txt) is the reviewed
allowlist: one row per surviving comment,

    file<TAB>sha1(prefix)<TAB>category[<TAB>reason]

The sha1 keys the comment's normalized text together with its file, so an
identical comment in two files is two rows. `check` (the default) fails
when a live comment has no row - a new comment must earn its place by
adding a reviewed row - and when a row's comment no longer exists, so
deletions keep the inventory honest. `--update` rewrites the inventory
from the live tree, keeping the category and reason of surviving rows and
marking brand-new rows `pending` until a reviewer edits them.

The row's category carries the audit classification: `decision` records a
non-obvious durable decision, `contract` carries information code cannot
(a tool's exit-code contract, a documented test seam, a stable name
another system requires), `pending` is unreviewed. Reasons are free text.

Extracted comment forms: `#` in .py (tokenized), .sh, .toml, .yml/.yaml;
`//` line comments and `/* */` blocks in .mjs/.mts/.ts/.js and .vue
scripts; `<!-- -->` in .vue; `/* */` in .css. Excluded: tests/fixtures/,
.venv/, target/, node_modules/, .metrics/, and the inventory itself. Only
comments starting a line are detected in the brace languages - the
ratchet's scope is line and block comments, not trailing fragments.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import re
import sys
import tokenize
from pathlib import Path

INVENTORY_NAME = "comment-inventory.txt"
# Generated, vendored, and build trees: copies of real sources an editable
# install or a test run leaves behind. Their comments are the originals',
# not new claims. `build/` is the setuptools tree (gitignored).
EXCLUDED_PREFIXES = (
    "tests/fixtures/",
    ".venv/",
    "target/",
    "node_modules/",
    "build/",
    ".metrics/",
)
DEFAULT_CATEGORY = "pending"

# A comment is a contract when an external system or tool imposes it and
# the constraint is still true. Everything else survives as a decision
# record or fails the audit.
CONTRACT_PATTERNS = (
    r"^Exit[- ]code contract",
    r"^Mutator exit codes:",
    r"^# Exit-code contract",
    r"mutator --help",
    r"crapper looks existing coverage up",
    r"MUTATOR environment variable replaces",
    r"DRYER environment variable replaces",
    r"Test seam:",
    r"workflow name .Gate. is a contract",
    r"Registry for .pre-commit. users",
    r"^\$1 is the caller",
    r"^\$1 is the caller's log tag",
    r"No shebang: this file is sourced",
    r"The MUTATOR environment variable",
    r"required heading|REQUIRED_TOOL_HEADINGS",
    r"is a contract",
)


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).lower()


def digest(file: str, text: str) -> str:
    return hashlib.sha1(f"{file}:{normalize(text)}".encode()).hexdigest()[:12]


def _shell_lines(path: Path):
    first = True
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        stripped = line.strip()
        if first:
            first = False
            if stripped.startswith("#!"):
                continue
        if stripped.startswith("#"):
            yield i, stripped


def _brace_lines(path: Path):
    in_block = False
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        stripped = line.strip()
        if in_block:
            yield i, stripped
            if "*/" in stripped:
                in_block = False
            continue
        if stripped.startswith("/*"):
            yield i, stripped
            if "*/" not in stripped:
                in_block = True
            continue
        if stripped.startswith("//"):
            yield i, stripped


def _python_lines(path: Path):
    try:
        source = path.read_bytes()
    except OSError:
        return
    try:
        for token in tokenize.tokenize(io.BytesIO(source).readline):
            if token.type == tokenize.COMMENT:
                yield token.start[0], token.string.strip()
    except (SyntaxError, tokenize.TokenError, IndentationError):
        return


def extract(root: Path):
    """Yield (relative file, line, text) for every comment in scope."""
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith(EXCLUDED_PREFIXES) or rel.endswith(INVENTORY_NAME):
            continue
        suffix = path.suffix
        name = path.name
        if suffix == ".py":
            yield from ((rel, line, text) for line, text in _python_lines(path))
        elif (
            suffix == ".sh"
            or (suffix == "" and name in {"crap4c", "dry4c", "mutate4c"})
            or suffix in (".toml", ".yml", ".yaml")
        ):
            yield from ((rel, line, text) for line, text in _shell_lines(path))
        elif suffix in (".mjs", ".mts", ".ts", ".js", ".css"):
            yield from ((rel, line, text) for line, text in _brace_lines(path))
        elif suffix == ".vue":
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in re.finditer(r"<!--(.*?)-->", text, re.DOTALL):
                line = text[: match.start()].count("\n") + 1
                body = re.sub(r"\s+", " ", match.group(1)).strip()
                yield rel, line, body
            yield from ((rel, line, t) for line, t in _brace_lines(path))


def load_inventory(path: Path):
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        rows[(parts[0], parts[1])] = tuple(parts[2:])
    return rows


def inventory_path(root: Path) -> Path:
    return root / "scripts" / "checks" / INVENTORY_NAME


def check(root: Path, inventory: Path) -> int:
    rows = load_inventory(inventory)
    live = {}
    for file, line, text in extract(root):
        live[(file, digest(file, text))] = (line, text)

    problems = []
    for key, (line, text) in sorted(live.items()):
        if key not in rows:
            file = key[0]
            problems.append(f"new comment: {file}:{line} {text[:90]}")
    for key, row in sorted(rows.items()):
        if key not in live:
            problems.append(f"stale inventory row: {key[0]} ({row[0]})")

    if problems:
        print(f"comment ratchet: {len(problems)} problem(s)", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        print(
            "A comment survives only when it earns its place: add a reviewed row "
            "to scripts/checks/comment-inventory.txt (category decision or contract, "
            "with a reason for contracts), or delete the comment.",
            file=sys.stderr,
        )
        return 1
    return 0


def update(root: Path, inventory: Path) -> int:
    rows = load_inventory(inventory) if inventory.exists() else {}
    lines = []
    seen = set()
    for file, _line, text in extract(root):
        key = (file, digest(file, text))
        if key in seen:
            continue
        seen.add(key)
        if key in rows:
            category, reason = rows[key][0], (rows[key][1] if len(rows[key]) > 1 else "")
        else:
            category = (
                "contract"
                if any(re.search(pattern, text, re.IGNORECASE) for pattern in CONTRACT_PATTERNS)
                else DEFAULT_CATEGORY
            )
            reason = ""
        lines.append("\t".join([file, key[1], category, reason]).rstrip())
    # LF on every platform: the repo normalizes to LF, and a CRLF
    # working copy would churn every row against it.
    inventory.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"comment ratchet: wrote {len(lines)} rows to {inventory}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Comment ratchet")
    parser.add_argument("--root", default=".", help="repository root to scan")
    parser.add_argument("--inventory", default=None, help="inventory file (default under --root)")
    parser.add_argument("--update", action="store_true", help="rewrite the inventory from the tree")
    options = parser.parse_args(argv)

    root = Path(options.root).resolve()
    inventory = Path(options.inventory) if options.inventory else inventory_path(root)
    if not root.is_dir():
        parser.error(f"not a directory: {root}")
    if options.update:
        return update(root, inventory)
    return check(root, inventory)


if __name__ == "__main__":
    sys.exit(main())
