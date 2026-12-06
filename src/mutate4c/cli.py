"""Command line for the C mutation tool."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mutate4c.coverage import covered_lines
from mutate4c.crapper_link import ensure_crapper
from mutate4c.engine import mutate_file, restore_backups, scan_file
from mutate4c.report import format_results, format_site_log
from mutate4c.runner import CommandRunner
from quality4c.options import Spec, parse_arguments
from quality4c.sources import GitStatusError, changed_files, positionals


def _skipped_directory_text() -> str:
    """The directories the walker skips, named the same way in --help."""

    names = {
        ".cache",
        ".git",
        ".hg",
        ".idea",
        ".metrics",
        ".svn",
        ".venv",
        "CMakeFiles",
        "__pycache__",
        "__tests__",
        "build",
        "cmake-build-*",
        "coverage",
        "dist",
        "out",
        "spec",
        "specs",
        "target",
        "test",
        "testdata",
        "tests",
        "vendor",
        "venv",
    }
    try:
        crapper = ensure_crapper()
        names = (
            set(crapper.discover.SKIP_DIRS) | set(crapper.discover.TEST_DIRS) | {"cmake-build-*"}
        )
    except ImportError:
        pass
    ordered = sorted(names)
    return ", ".join(ordered[:-1]) + ", and " + ordered[-1]


HELP = f"""\
Usage: mutate4c [options] [path-or-filter ...]

Discover mutation sites in C, run the project's tests against each one, and
write `.metrics/mutate` for uml-viewer. Function names, namespaces, and line
spans are the ones crap4c writes into `.metrics/crap.edn`.

A form id is `defn/<name>` or, for a function with internal linkage, `defn-/<name>`.
uml-viewer joins that name to the operation and joins `:namespace` to the
function's source module.

Options:
  -h, --help                    Print this help and exit.
  --root <path>                 Project root. Metrics are written here.
                                Default: the current directory.
  -s, --source-root <path>      Walk this tree instead of the project root.
                                May be repeated.
  --changed                     Mutate added and modified source files from
                                git status.
  --scan                        List mutation sites. Do not run tests or
                                write metrics.
  --mutate-all                  Run every covered site, including ones the
                                last snapshot already killed.
  --since-last-run              Run survivors and sites in new or rewritten
                                functions. This is the default when a snapshot
                                exists.
  --lines <n,n,...>             Run only mutations on these source lines.
  --no-coverage                 Treat every site as covered.
  --use-existing-coverage       Read coverage already on disk. Same as
                                --reuse-coverage.
  --reuse-coverage              Read coverage already on disk.
  --coverage-command <cmd>      Run this command instead of gcovr, then read
                                the report it wrote.
  --test-command <cmd>          Run this command for the baseline and every
                                mutant. The working directory is the project
                                root.
  --timeout-factor <number>     Mutant timeout, as a multiple of the baseline
                                duration. Default: 10. The timeout is at least
                                2 seconds.
  --mutation-warning <number>   Warn when a file selects more covered sites
                                than this. Default: 50.
  --max-workers <number>        Run at most this many mutants of one file at
                                once. Default: one per core. The run uses the
                                smaller of this limit, the cores, and the
                                number of selected sites.
  --verbose                     Print each test command and each mutant.

Arguments:
  path              File or directory to mutate. Test paths are skipped.
  filter            When the argument is not a path, only source files whose
                    path contains this text are mutated.

With no paths, C source files under the project root are mutated. Directories
named {_skipped_directory_text()} are skipped, as are test_*.c and *_test.c.

The default, once a snapshot exists, reruns survivors and sites in functions
whose text changed. Killed mutants in unchanged functions are kept.

Selected mutants of one file run at the same time, one worker per core unless
--max-workers says otherwise. A worker is an isolated project copy under
target/mutation-workers with its own copy of the mutated file. The project
tree is left unchanged. A copy left under target/mutator-backup/ by an
interrupted older run is restored before a non-scan run.

Exit codes:
  0  every executed mutant was killed, or there was nothing to run
  1  usage error
  2  baseline tests failed
  3  at least one mutant survived

Coverage, when it is produced, runs:
  C            gcovr --lcov, written to target/coverage/c/lcov.info

The test plan is detected at the project root:
  CMakeLists.txt   ctest --output-on-failure
  Makefile         make test
  otherwise        a command that fails; pass --test-command

A site on a line the report does not mark as hit is uncovered and is not run.
A missing coverage report makes every site uncovered.
"""


@dataclass
class Options:
    action: str
    message: str = ""
    exit_code: int = 0
    project_root: Path = field(default_factory=lambda: Path("."))
    source_roots: list[str] = field(default_factory=list)
    positionals: list[str] = field(default_factory=list)
    scan: bool = False
    mutate_all: bool = False
    since_last_run: bool = False
    lines: set[int] | None = None
    no_coverage: bool = False
    use_existing_coverage: bool = False
    coverage_command: str | None = None
    test_command: str | None = None
    timeout_factor: float = 10.0
    mutation_warning: int = 50
    max_workers: int | None = None
    changed: bool = False
    verbose: bool = False


def _workers(value: str) -> int:
    try:
        count = int(value)
    except ValueError:
        raise ValueError("--max-workers requires a positive integer") from None
    if count < 1:
        raise ValueError("--max-workers requires a positive integer")
    return count


def _lines(value: str) -> set[int]:
    found = set()
    for piece in value.split(","):
        piece = piece.strip()
        if not piece:
            continue
        number = int(piece)
        if number < 1:
            raise ValueError("--lines requires positive line numbers")
        found.add(number)
    if not found:
        raise ValueError("--lines requires a line number")
    return found


def _usage_error(message: str) -> Options:
    return Options(action="help", message=f"{message}\n\n{HELP}", exit_code=1)


def _append_source(options: Options, value: str) -> None:
    options.source_roots.append(value)


def _set_root(options: Options, value: str) -> None:
    options.project_root = Path(value)


def _set_coverage_command(options: Options, value: str) -> None:
    options.coverage_command = value


def _set_test_command(options: Options, value: str) -> None:
    options.test_command = value


def _set_timeout_factor(options: Options, value: str) -> None:
    options.timeout_factor = float(value)
    if options.timeout_factor <= 0:
        raise ValueError("--timeout-factor requires a positive number")


def _set_mutation_warning(options: Options, value: str) -> None:
    options.mutation_warning = int(value)


def _set_max_workers(options: Options, value: str) -> None:
    options.max_workers = _workers(value)


def _set_lines(options: Options, value: str) -> None:
    options.lines = _lines(value)


_VALUED = {
    "-s": _append_source,
    "--source-root": _append_source,
    "--root": _set_root,
    "--coverage-command": _set_coverage_command,
    "--test-command": _set_test_command,
    "--timeout-factor": _set_timeout_factor,
    "--mutation-warning": _set_mutation_warning,
    "--max-workers": _set_max_workers,
    "--lines": _set_lines,
}
_FLAGS = {
    "--no-coverage": ("no_coverage", True),
    "--use-existing-coverage": ("use_existing_coverage", True),
    "--reuse-coverage": ("use_existing_coverage", True),
    "--changed": ("changed", True),
    "--scan": ("scan", True),
    "--mutate-all": ("mutate_all", True),
    "--since-last-run": ("since_last_run", True),
    "--verbose": ("verbose", True),
}


def _coverage_conflict(options: Options) -> Options | None:
    if options.no_coverage and options.coverage_command:
        return _usage_error("--no-coverage cannot be combined with --coverage-command")
    return None


def _mutate_conflicts(options: Options) -> Options | None:
    if options.mutate_all and options.since_last_run:
        return _usage_error("--mutate-all cannot be combined with --since-last-run")
    if options.scan and options.mutate_all:
        return _usage_error("--scan cannot be combined with --mutate-all")
    if options.scan and options.max_workers is not None:
        return _usage_error("--scan cannot be combined with --max-workers")
    return None


def _usage_conflicts(options: Options) -> Options | None:
    conflict = _mutate_conflicts(options)
    if conflict is not None:
        return conflict
    return _coverage_conflict(options)


_SPEC = Spec(
    options=Options,
    action="mutate",
    help_text=HELP,
    valued=_VALUED,
    flags=_FLAGS,
    check=_usage_conflicts,
)


def parse_args(argv: list[str] | None = None) -> Options:
    return parse_arguments(_SPEC, argv)


def _changed_sources(root: Path, crapper) -> list[Path]:
    skip = set(crapper.discover.SKIP_DIRS) | set(crapper.discover.TEST_DIRS)
    root_resolved = root.resolve()
    files = []
    for path in changed_files(root):
        relative = path.relative_to(root_resolved)
        if any(part in skip or crapper.discover.skipped_dir(part) for part in relative.parts):
            continue
        if crapper.discover.language_of(path) is None:
            continue
        if crapper.discover.is_test_file(path):
            continue
        files.append(path)
    return files


def _is_source(path: Path, crapper) -> bool:
    if crapper.discover.language_of(path) is None:
        return False
    return not crapper.discover.is_test_file(path)


def _explicit_sources(existing: list[Path], crapper) -> list[Path]:
    files = []
    for path in existing:
        if path.is_dir():
            files.extend(crapper.discover.iter_source_files([path]))
            continue
        if _is_source(path, crapper):
            files.append(path)
            continue
        if crapper.discover.is_test_file(path):
            print(f"Skipping test file {path}", file=sys.stderr)
    return files


def _choose_files(options: Options, root: Path, existing: list[Path], crapper) -> list[Path]:
    if options.changed:
        return _changed_sources(root, crapper)
    if options.source_roots:
        return crapper.discover.iter_source_files(
            [(root / path).resolve() for path in options.source_roots]
        )
    if existing:
        return _explicit_sources(existing, crapper)
    return crapper.discover.iter_source_files([root])


def _matching(files: list[Path], filters: list[str]) -> list[Path]:
    if not filters:
        return files
    return [path for path in files if any(item in path.as_posix() for item in filters)]


def _inside_root(files: list[Path], root: Path) -> list[Path]:
    inside = []
    for path in files:
        try:
            path.resolve().relative_to(root)
        except ValueError:
            print(f"Skipping {path}; it is outside {root}", file=sys.stderr)
            continue
        inside.append(path.resolve())
    return inside


def select_files(options: Options) -> list[Path]:
    crapper = ensure_crapper()
    root = options.project_root.resolve()
    existing, filters = positionals(root, options.positionals)
    files = _choose_files(options, root, existing, crapper)
    return sorted(
        set(_inside_root(_matching(files, filters), root)), key=lambda item: item.as_posix()
    )


def _command_tail(result) -> int:
    tail = "\n".join(result.output.splitlines()[-20:])
    if tail:
        print(tail, file=sys.stderr)
    return result.code


def _run_coverage_command(command: str, options: Options, root: Path) -> int:
    result = CommandRunner(verbose=options.verbose).run(command, root, None)
    if result.code == 0:
        return 0
    print(
        f"Coverage command exited {result.code}. Reports already on disk will not be read.",
        file=sys.stderr,
    )
    return _command_tail(result)


def _prepare_coverage(options: Options, root: Path, files: list[Path]) -> int:
    """Run coverage generation. A failed command's code is returned as-is.

    Reports already on disk are left unread when the command fails, so a stale
    100% report cannot score the run.
    """

    if options.no_coverage or options.use_existing_coverage or options.scan:
        return 0
    if options.coverage_command:
        return _run_coverage_command(options.coverage_command, options, root)
    crapper = ensure_crapper()
    code = crapper.runners.run_coverage(root, files, None)
    if isinstance(code, int) and code != 0:
        return code
    return 0


def _coverage_for(options: Options, root: Path, path: Path) -> set[int] | None:
    if options.no_coverage:
        return None
    return covered_lines(root, path)


def _print_help(options: Options) -> int:
    stream = sys.stdout if options.exit_code == 0 else sys.stderr
    ending = "" if options.message.endswith("\n") else "\n"
    print(options.message, file=stream, end=ending)
    return options.exit_code


def _require_crapper() -> str | None:
    try:
        ensure_crapper()
    except ImportError as exc:
        return str(exc)
    return None


def _restore(root: Path) -> None:
    for path in restore_backups(root):
        print(f"Restored {path} from an interrupted mutation.", file=sys.stderr)


def _scan(options: Options, root: Path, files: list[Path]) -> int:
    for path in files:
        print(
            scan_file(
                path,
                root,
                covered_lines=_coverage_for(options, root, path),
                ignore_coverage=options.no_coverage,
                lines=options.lines,
            ),
            end="",
        )
    return 0


def _record(result, forms: list, written: list[str]) -> str:
    if result.skipped:
        print(f"Skipping {result.path}: {result.skipped}", file=sys.stderr)
        return "skip"
    if result.baseline_failed:
        print(result.baseline_message, file=sys.stderr)
        return "baseline"
    print(format_site_log(result.sites, result.statuses), end="")
    forms.extend(result.forms)
    written.extend(result.written)
    if any(form.survived for form in result.forms):
        return "survived"
    return "ok"


def _finish(baseline_failed: bool, survived: bool) -> int:
    if baseline_failed:
        return 2
    if survived:
        return 3
    return 0


def _mutate_files(options: Options, root: Path, files: list[Path]) -> int:
    runner = CommandRunner(verbose=options.verbose)
    baselines: dict[tuple[tuple[str, ...], str], tuple[bool, float, str]] = {}
    forms: list[Any] = []
    written: list[str] = []
    baseline_failed = False
    survived = False
    for path in files:
        result = mutate_file(
            path,
            root,
            runner=runner,
            covered_lines=_coverage_for(options, root, path),
            ignore_coverage=options.no_coverage,
            mutate_all=options.mutate_all,
            lines=options.lines,
            test_command=options.test_command,
            timeout_factor=options.timeout_factor,
            mutation_warning=options.mutation_warning,
            baselines=baselines,
            max_workers=options.max_workers,
        )
        outcome = _record(result, forms, written)
        if outcome == "baseline":
            baseline_failed = True
        elif outcome == "survived":
            survived = True
    if forms:
        print(format_results(forms), end="")
    for name in written:
        print(f"Wrote {name}", file=sys.stderr)
    return _finish(baseline_failed, survived)


def run(argv: list[str] | None = None) -> int:
    options = parse_args(argv)
    if options.action == "help":
        return _print_help(options)
    missing = _require_crapper()
    if missing:
        print(missing, file=sys.stderr)
        return 2
    root = options.project_root.resolve()
    try:
        files = select_files(options)
    except GitStatusError as exc:
        print(exc.message, file=sys.stderr)
        return exc.code
    if not files:
        print("No source files to mutate.")
        return 0
    if not options.scan:
        _restore(root)
    coverage = _prepare_coverage(options, root, files)
    if coverage != 0:
        return coverage
    if options.scan:
        return _scan(options, root, files)
    return _mutate_files(options, root, files)


def main(argv: list[str] | None = None) -> None:
    sys.exit(run(argv))
