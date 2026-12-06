"""Run gcovr, then leave its LCOV report for the loader.

A missing gcovr or a failed run is reported and does not stop analysis; the
functions then score 0% because the report is absent.
"""

from __future__ import annotations

import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from crap4c.discover import language_of

_GCOVR_REPORT = Path("target") / "coverage" / "c" / "lcov.info"


def _warn(message: str) -> None:
    print(message, file=sys.stderr)


def _show(command: str | list[str]) -> str:
    if isinstance(command, str):
        return command
    return " ".join(shlex.quote(part) for part in command)


def run_shell(command: str | list[str], cwd: Path) -> int:
    """Run a coverage command.

    A list is an argument vector and does not go through a shell, so a path
    with spaces or metacharacters stays one argument. A string is a command
    the user typed in `--coverage-command` and runs in a shell.
    """

    _warn(f"+ ({cwd}) {_show(command)}")
    try:
        if isinstance(command, str):
            completed = subprocess.run(command, cwd=cwd, shell=True)
        else:
            completed = subprocess.run(list(command), cwd=cwd)
    except OSError as exc:
        _warn(f"Coverage command failed to start: {exc}")
        return 127
    return completed.returncode


def _prepare_report(report: Path) -> None:
    report.parent.mkdir(parents=True, exist_ok=True)
    report.unlink(missing_ok=True)


def _cover_c(root: Path, files: list[Path]) -> int:
    if not any(language_of(file) == "c" for file in files):
        return 0
    report = root / _GCOVR_REPORT
    _prepare_report(report)
    if shutil.which("gcovr") is None:
        _warn("gcovr is not installed. C coverage will score 0%.")
        return 1
    command = ["gcovr", "--lcov", "--output", _GCOVR_REPORT.as_posix()]
    code = run_shell(command, root)
    if code != 0:
        _warn(f"C coverage exited {code}. C coverage will score 0%.")
    return code


def run_coverage(root: Path, files: list[Path], command: str | None) -> int:
    """Generate the C coverage report.

    Returns zero on success and non-zero when the producer failed, so the
    caller must not read reports already on disk. The gcovr path removes its
    stale report first; a missing tool or failed run warns and leaves no
    report, so functions score 0%.
    """

    root = root.resolve()
    if command:
        code = run_shell(command, root)
        if code != 0:
            _warn(
                f"Coverage command exited {code}. "
                "Reports already on disk will not be read."
            )
        return code
    return _cover_c(root, files)
