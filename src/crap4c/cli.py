"""Command line for the C CRAP tool."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from crap4c.analyze import analyze_files
from crap4c.coverage import CoverageBundle, load_bundle
from crap4c.discover import (
    SKIP_DIRS,
    TEST_DIRS,
    in_skipped_dir,
    is_test_file,
    iter_source_files,
    language_of,
)
from crap4c.metrics import write_metrics
from crap4c.report import format_report
from crap4c.runners import run_coverage
from quality4c.options import Spec, parse_arguments
from quality4c.sources import (
    SourceRules,
    apply_filters,
    positionals,
    selected_files,
)

_SKIPPED_DIRS = ", ".join(sorted(SKIP_DIRS | TEST_DIRS | {"cmake-build-*"}))
_TEST_PATTERNS = "test_*.c, *_test.c"

HELP = f"""\
Usage: crap4c [options] [path-or-filter ...]

Find every C function unit and score it with the CRAP metric
CRAP = CC² × (1 − coverage)³ + CC. Writes .metrics/crap.edn for uml-viewer
and prints a report sorted worst first.

C source: .c and .h files.

Options:
  -h, --help                    Print this help and exit.
  --root <path>                 Project root. Metrics are written here.
                                Default: the current directory.
  -s, --source-root <path>      Walk this tree instead of the project root.
                                May be repeated.
  --changed                     Analyze added and modified source files from
                                git status.
  --no-coverage                 Score complexity only. Coverage and CRAP are N/A.
  --use-existing-coverage       Read coverage already on disk. Do not rerun tests.
  --coverage-command <cmd>      Run this command instead of gcovr, then read
                                the reports it wrote.
  --threshold <number>          Exit 2 when the worst CRAP score is above this.

Arguments:
  path              File or directory to analyze. Test paths are included when
                    you name them explicitly.
  filter            When the argument is not a path, only source files whose
                    path contains this text are analyzed.

With no paths, source files under the project root are analyzed. Directories
named {_SKIPPED_DIRS} are skipped, as are {_TEST_PATTERNS}.

Coverage, when it is produced:
  C            gcovr --lcov, written to target/coverage/c/lcov.info

uml-viewer joins .metrics/crap.edn on :namespace and :name.
  C            dotted source path, and the function name
"""


@dataclass
class Options:
    action: str
    message: str = ""
    exit_code: int = 0
    project_root: Path = field(default_factory=lambda: Path("."))
    source_roots: list[str] = field(default_factory=list)
    positionals: list[str] = field(default_factory=list)
    no_coverage: bool = False
    use_existing_coverage: bool = False
    coverage_command: str | None = None
    threshold: float | None = None
    changed: bool = False


def _usage_error(message: str) -> Options:
    return Options(action="help", message=f"{message}\n\n{HELP}", exit_code=1)


def _append_source(options: Options, value: str) -> None:
    options.source_roots.append(value)


def _set_root(options: Options, value: str) -> None:
    options.project_root = Path(value)


def _set_coverage_command(options: Options, value: str) -> None:
    options.coverage_command = value


def _set_threshold(options: Options, value: str) -> None:
    try:
        options.threshold = float(value)
    except ValueError as exc:
        raise ValueError("--threshold requires a number") from exc


_VALUED = {
    "-s": _append_source,
    "--source-root": _append_source,
    "--root": _set_root,
    "--coverage-command": _set_coverage_command,
    "--threshold": _set_threshold,
}
_FLAGS = {
    "--no-coverage": ("no_coverage", True),
    "--use-existing-coverage": ("use_existing_coverage", True),
    "--changed": ("changed", True),
}


def _coverage_conflict(options: Options) -> Options | None:
    if options.no_coverage and options.coverage_command:
        return _usage_error("--no-coverage cannot be combined with --coverage-command")
    return None


_SPEC = Spec(
    options=Options,
    action="analyze",
    help_text=HELP,
    valued=_VALUED,
    flags=_FLAGS,
    check=_coverage_conflict,
)


def parse_args(argv: list[str] | None = None) -> Options:
    return parse_arguments(_SPEC, argv)


class GitError(Exception):
    """git could not describe the working tree. `code` is git's status."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


def _git(root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _named_files(status: str, top: Path, limit: Path) -> list[Path]:
    found: list[Path] = []
    for entry in status.split("\0"):
        if len(entry) < 4:
            continue
        path = (top / entry[3:]).resolve()
        if path.is_file() and path.is_relative_to(limit):
            found.append(path)
    return found


def _changed_files(root: Path) -> list[Path]:
    """Added and modified files from git, including files in new directories.

    Paths come from `git status -z`, which does not quote non-ASCII names.
    They are resolved from the repository root, then limited to `root`, so
    `--root` can be a subdirectory. Deleted files are left out.
    """

    top_result = _git(root, ["rev-parse", "--show-toplevel"])
    if top_result.returncode != 0:
        raise GitError(top_result.returncode, top_result.stderr.strip() or "git status failed")
    status = _git(
        root,
        [
            "status",
            "--porcelain",
            "-z",
            "--no-renames",
            "--untracked-files=all",
            "--",
            ".",
        ],
    )
    if status.returncode != 0:
        raise GitError(status.returncode, status.stderr.strip() or "git status failed")
    return _named_files(status.stdout, Path(top_result.stdout.strip()), root.resolve())


def _changed_source(root: Path) -> list[Path]:
    return [
        path
        for path in _changed_files(root)
        if language_of(path) is not None
        and not is_test_file(path, root)
        and not in_skipped_dir(path, root)
    ]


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


def _show_help(options: Options) -> int:
    stream = sys.stdout if options.exit_code == 0 else sys.stderr
    print(options.message, file=stream, end="" if options.message.endswith("\n") else "\n")
    return options.exit_code


def _coverage_bundle(options: Options, root: Path, files: list[Path]):
    if options.no_coverage:
        return None
    if options.use_existing_coverage:
        return load_bundle(root)
    status = run_coverage(root, files, options.coverage_command)
    if status not in (0, None):
        return CoverageBundle()
    return load_bundle(root)


def _threshold_status(options: Options, entries) -> int:
    if options.threshold is None:
        return 0
    scored = [entry.crap for entry in entries if entry.crap is not None]
    if scored and max(scored) > options.threshold:
        print(
            f"CRAP threshold exceeded: {max(scored):.1f} > {options.threshold:.1f}",
            file=sys.stderr,
        )
        return 2
    return 0


def run(argv: list[str] | None = None) -> int:
    options = parse_args(argv)
    if options.action == "help":
        return _show_help(options)

    root = options.project_root.resolve()
    try:
        files = select_files(options)
    except GitError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code
    if not files:
        print("No source files to analyze.")
        return 0

    entries = analyze_files(files, root, _coverage_bundle(options, root, files))
    metrics = write_metrics(entries, root)
    print(format_report(entries), end="", flush=True)
    print(f"Wrote {metrics}", file=sys.stderr)
    return _threshold_status(options, entries)


def main(argv: list[str] | None = None) -> None:
    sys.exit(run(argv))
