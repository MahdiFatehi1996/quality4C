"""Find C source files and test files under a project root."""

import os
from pathlib import Path

EXTENSIONS = {
    ".c": "c",
    ".h": "c",
}

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".idea",
    ".venv",
    "venv",
    "node_modules",
    "vendor",
    "target",
    "dist",
    "build",
    "out",
    "coverage",
    ".metrics",
    "testdata",
    "__pycache__",
    ".cache",
    "CMakeFiles",
}

SKIP_DIR_PREFIXES = ("cmake-build-",)

TEST_DIRS = {"test", "tests", "spec", "specs", "__tests__"}


def language_of(path: str | Path) -> str | None:
    return EXTENSIONS.get(Path(path).suffix)


def skipped_dir(name: str) -> bool:
    return name in SKIP_DIRS or name.startswith(SKIP_DIR_PREFIXES)


def _below_root(path: Path, root: str | Path) -> Path:
    try:
        return path.resolve().relative_to(Path(root).resolve())
    except ValueError:
        return Path(path.name)


def is_test_file(path: str | Path, root: str | Path | None = None) -> bool:
    """Whether a source path is test code.

    With `root`, only segments below that walk root decide test-ness, so a
    project checked out under `tests/` is not itself test code. An explicit
    file named by the user is accepted by the caller, not by this check.
    """

    file_path = Path(path)
    name = file_path.name
    if name.endswith("_test.c") or (name.startswith("test_") and name.endswith(".c")):
        return True
    relative = _below_root(file_path, root) if root is not None else file_path
    return any(part in TEST_DIRS for part in relative.parts)


def in_skipped_dir(path: str | Path, root: str | Path) -> bool:
    """Whether a file sits in a generated or vendored directory below `root`."""

    relative = _below_root(Path(path), root)
    return any(skipped_dir(part) for part in relative.parts[:-1])


def _walk(root: Path) -> list[Path]:
    if not root.exists():
        return []
    if root.is_file():
        return [root]
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            name
            for name in dirnames
            if not skipped_dir(name) and name not in TEST_DIRS
        ]
        for name in filenames:
            path = Path(dirpath) / name
            if language_of(path) is None or is_test_file(path, root):
                continue
            found.append(path)
    return found


def iter_source_files(roots: list[Path]) -> list[Path]:
    files: set[Path] = set()
    for root in roots:
        for path in _walk(root):
            files.add(path.resolve())
    return sorted(files, key=lambda path: path.as_posix())
