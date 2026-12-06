"""Source-file selection shared by the crap4c, dry4c and mutate4c CLIs.

Each CLI turns its arguments into the same file list: positional arguments
split into existing paths and substring filters, `--changed` selection from
git status, and explicit files. What counts as source stays in each
package's discover module — the skipped directories and test rules differ
by design — and is injected through `SourceRules`.
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


class GitStatusError(Exception):
    """git status could not be read. `code` is git's own status."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def git_status(root: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", os.fspath(root), *args],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        message = os.fsdecode(result.stderr).strip() or "git status failed"
        raise GitStatusError(result.returncode, message)
    return result.stdout


def changed_files(root: Path) -> list[Path]:
    """Added and modified files under `root`, as paths from the repo root.

    `-z` keeps spaces and non-ASCII names intact. A missing path, including a
    deletion, is left out. A rename is the new file only.
    """

    toplevel = Path(os.fsdecode(git_status(root, "rev-parse", "--show-toplevel")).strip())
    status = git_status(
        root,
        "status",
        "--porcelain",
        "-z",
        "--no-renames",
        "--untracked-files=all",
        "--",
        ".",
    )
    root_resolved = root.resolve()
    found: list[Path] = []
    for entry in status.split(b"\0"):
        if len(entry) <= 3:
            continue
        path = (toplevel / os.fsdecode(entry[3:])).resolve()
        if not path.is_file() or not path.is_relative_to(root_resolved):
            continue
        found.append(path)
    return found


def positionals(root: Path, args: list[str]) -> tuple[list[Path], list[str]]:
    """Split CLI positionals into existing paths (resolved) and substring filters."""
    existing: list[Path] = []
    filters: list[str] = []
    for arg in args:
        candidate = Path(arg)
        if not candidate.is_absolute():
            candidate = root / arg
        if candidate.exists():
            existing.append(candidate.resolve())
        else:
            filters.append(arg)
    return existing, filters


@dataclass(frozen=True)
class SourceRules:
    """What a package counts as C source.

    The rules live in each package's discover module — the skipped
    directories and test conventions differ per tool — and only cross the
    boundary as callables, so every package keeps its own behavior.
    """

    language_of: Callable[[Path], str | None]
    iter_source_files: Callable[[list[Path]], list[Path]]
    changed_source: Callable[[Path], list[Path]]


def explicit_files(existing: list[Path], rules: SourceRules) -> list[Path]:
    """Expand the paths a user named: directories are walked, source files kept."""
    files: list[Path] = []
    for path in existing:
        if path.is_dir():
            files.extend(rules.iter_source_files([path]))
        elif rules.language_of(path) is not None:
            files.append(path)
    return files


def selected_files(
    changed: bool,
    source_roots: list[str],
    root: Path,
    existing: list[Path],
    rules: SourceRules,
) -> list[Path]:
    if changed:
        return rules.changed_source(root)
    if source_roots:
        return rules.iter_source_files([(root / path).resolve() for path in source_roots])
    if existing:
        return explicit_files(existing, rules)
    return rules.iter_source_files([root])


def apply_filters(files: list[Path], filters: list[str]) -> list[Path]:
    if not filters:
        return files
    return [path for path in files if any(item in path.as_posix() for item in filters)]
