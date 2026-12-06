"""Command line for the C structural duplication finder."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

from dry4c.discover import SKIP_DIRS, TEST_DIRS, is_test_file, iter_source_files, language_of
from dry4c.report import format_text, render_edn, write_metrics
from dry4c.scan import find_duplicates, scan_files
from quality4c.options import Spec, parse_arguments
from quality4c.sources import (
    GitStatusError,
    SourceRules,
    apply_filters,
    changed_files,
    positionals,
    selected_files,
)


def _skipped_directory_text() -> str:
    ordered = sorted(set(SKIP_DIRS) | set(TEST_DIRS))
    return ", ".join(ordered[:-1]) + ", and " + ordered[-1]


HELP = f"""\
Usage: dry4c [options] [path-or-filter ...]

Find candidate duplicate code in C. Each function is normalized — call names,
operators, and tree shape stay; local names, field names, type names, and
literal values do not — and compared with the other functions. The score is
Jaccard similarity of those structural fingerprints, the same score as dry4clj.

Prints a report and writes .metrics/dry.edn.

Languages: C (.c .h).

Options:
  -h, --help                    Print this help and exit.
  --root <path>                 Project root. Metrics are written here.
                                Default: the current directory.
  -s, --source-root <path>      Walk this tree instead of the project root.
                                May be repeated.
  --changed                     Compare added and modified source files from
                                git status.
  --threshold N                 Minimum similarity score, default 0.82.
  --min-lines N                 Minimum source lines in a candidate function,
                                default 4.
  --min-nodes N                 Minimum normalized syntax nodes, default 20.
  --format F                    text or edn, default text.
  --edn                         Same as --format edn.
  --text                        Same as --format text.

Arguments:
  path              File or directory to compare. Test paths are included when
                    you name them explicitly.
  filter            When the argument is not a path, only source files whose
                    path contains this text are compared.

With no paths, source files under the project root are compared. Directories
named {_skipped_directory_text()} are skipped, as are *_test.c and test_*.c
files.

C compares function definitions with a body, including static and inline
functions in headers. A function nested inside another function stays part of
the enclosing function. A function is only compared with another C function.

Exit codes:
  0  the report was written
  1  usage error
  2  unknown output format
"""


@dataclass
class Options:
    action: str
    message: str = ""
    exit_code: int = 0
    project_root: Path = field(default_factory=lambda: Path("."))
    source_roots: list[str] = field(default_factory=list)
    positionals: list[str] = field(default_factory=list)
    threshold: float = 0.82
    min_lines: int = 4
    min_nodes: int = 20
    format: str = "text"
    changed: bool = False


def _number(value: str, option: str) -> float:
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"{option} requires a number") from exc


def _count(value: str, option: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{option} requires an integer") from exc
    if parsed < 0:
        raise ValueError(f"{option} requires a non-negative integer")
    return parsed


def _usage_error(message: str) -> Options:
    return Options(action="help", message=f"{message}\n\n{HELP}", exit_code=1)


def _append_source(options: Options, value: str) -> None:
    options.source_roots.append(value)


def _set_root(options: Options, value: str) -> None:
    options.project_root = Path(value)


def _set_threshold(options: Options, value: str) -> None:
    options.threshold = _number(value, "--threshold")


def _set_min_lines(options: Options, value: str) -> None:
    options.min_lines = _count(value, "--min-lines")


def _set_min_nodes(options: Options, value: str) -> None:
    options.min_nodes = _count(value, "--min-nodes")


def _set_format(options: Options, value: str) -> None:
    options.format = value


_VALUED = {
    "-s": _append_source,
    "--source-root": _append_source,
    "--root": _set_root,
    "--threshold": _set_threshold,
    "--min-lines": _set_min_lines,
    "--min-nodes": _set_min_nodes,
    "--format": _set_format,
}
_FLAGS = {
    "--edn": ("format", "edn"),
    "--text": ("format", "text"),
    "--changed": ("changed", True),
}


def _format_conflict(options: Options) -> Options | None:
    if options.format not in {"text", "edn"}:
        return Options(
            action="format",
            message=f"Unknown format: {options.format}\n",
            exit_code=2,
        )
    return None


_SPEC = Spec(
    options=Options,
    action="scan",
    help_text=HELP,
    valued=_VALUED,
    flags=_FLAGS,
    check=_format_conflict,
)


def parse_args(argv: list[str] | None = None) -> Options:
    return parse_arguments(_SPEC, argv)


def _tracked_source(path: Path, root: Path | None = None) -> bool:
    parts = path.parts
    if root is not None:
        try:
            parts = path.resolve().relative_to(root.resolve()).parts
        except ValueError:
            return False
    if not SKIP_DIRS.isdisjoint(parts):
        return False
    if language_of(path) is None:
        return False
    return not is_test_file(path, root)


def _changed_source(root: Path) -> list[Path]:
    return [path for path in changed_files(root) if _tracked_source(path, root)]


_RULES = SourceRules(
    language_of=language_of, iter_source_files=iter_source_files, changed_source=_changed_source
)


def select_files(options: Options) -> list[Path]:
    root = options.project_root.resolve()
    existing, filters = positionals(root, options.positionals)
    files = apply_filters(
        selected_files(options.changed, options.source_roots, root, existing, _RULES), filters
    )
    return sorted({path.resolve() for path in files}, key=lambda path: path.as_posix())


def _print_help(options: Options) -> int:
    stream = sys.stdout if options.exit_code == 0 else sys.stderr
    print(options.message, file=stream, end="" if options.message.endswith("\n") else "\n")
    return options.exit_code


def _report(options: Options, root: Path, files: list[Path]) -> int:
    entries, warnings = scan_files(files, root, options.min_lines, options.min_nodes)
    for warning in warnings:
        print(f"dry4c: {warning}", file=sys.stderr)
    candidates = find_duplicates(entries, options.threshold)
    metrics = write_metrics(candidates, root)
    report = render_edn(candidates) if options.format == "edn" else format_text(candidates)
    print(report, end="")
    print(f"Wrote {metrics}", file=sys.stderr)
    return 0


def _scan(options: Options) -> int:
    root = options.project_root.resolve()
    try:
        files = select_files(options)
    except GitStatusError as exc:
        print(exc.message, file=sys.stderr)
        return exc.code
    if not files:
        print("No source files to analyze.")
        return 0
    return _report(options, root, files)


def run(argv: list[str] | None = None) -> int:
    options = parse_args(argv)
    if options.action == "help":
        return _print_help(options)
    if options.action == "format":
        print(options.message, file=sys.stderr, end="")
        return options.exit_code
    return _scan(options)


def main(argv: list[str] | None = None) -> None:
    sys.exit(run(argv))
