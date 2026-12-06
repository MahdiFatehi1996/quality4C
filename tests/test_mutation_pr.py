"""Behavior of the pull-request mutation gate (scripts/checks/mutation-pr.sh).

The real mutator runs only where its symlink worker overlays work (ubuntu
CI), so these tests exercise the wiring through the script's MUTATOR seam:
which flags the script passes to mutator, and how each mutator exit code
maps to the gate verdict (0 passes; 2, a failed baseline, and 3, a
survivor in a changed function, both block). The scratch trees run the
script's real coverage phase, so a stub test also proves the gate only
reaches mutator when the suite under coverage passes.
"""

import subprocess
from pathlib import Path

from test_quality_gate import CLEAN_MODULE, CLEAN_TEST, DEV_ENV, seeded_repo

# The stub prints this before exiting 3, the way mutator names a surviving
# site in its own output.
STUB_SITE = "SURVIVOR src/crap4c/seeded.py defn/add"


def run_gate(repo: Path, mutator: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "scripts/checks/mutation-pr.sh"],
        cwd=repo,
        env={**DEV_ENV, "MUTATOR": mutator},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def stub(code: int) -> str:
    return f'printf "%s\\n" "$@" > stub-args.txt\necho "{STUB_SITE}"\nexit {code}'


def test_the_script_passes_mutator_the_differential_flags(tmp_path: Path) -> None:
    repo = seeded_repo(tmp_path, CLEAN_MODULE, CLEAN_TEST)
    result = run_gate(repo, stub(0))
    assert result.returncode == 0, result.stderr
    assert "[mutation-pr] OK" in result.stdout
    args = (repo / "stub-args.txt").read_text(encoding="utf-8")
    assert "--changed" in args
    assert "--use-existing-coverage" in args
    assert "--test-command" in args
    assert "--max-workers" in args


def test_a_failing_suite_never_reaches_mutator(tmp_path: Path) -> None:
    repo = seeded_repo(tmp_path, CLEAN_MODULE, "def test_fails() -> None:\n    assert False\n")
    result = run_gate(repo, stub(0))
    assert result.returncode != 0
    assert "mutation cannot judge the PR" in result.stderr
    assert not (repo / "stub-args.txt").exists()


def test_a_survivor_in_a_changed_function_blocks_the_gate(tmp_path: Path) -> None:
    repo = seeded_repo(tmp_path, CLEAN_MODULE, CLEAN_TEST)
    result = run_gate(repo, stub(3))
    assert result.returncode == 1
    # The surviving site is named: mutator's own report passes through, and
    # the failure message points at it.
    assert STUB_SITE in result.stdout
    assert "a mutant survived in a changed function" in result.stderr


def test_a_failed_baseline_blocks_the_gate(tmp_path: Path) -> None:
    repo = seeded_repo(tmp_path, CLEAN_MODULE, CLEAN_TEST)
    result = run_gate(repo, stub(2))
    assert result.returncode == 1
    assert "baseline" in result.stderr


def test_a_usage_error_blocks_the_gate(tmp_path: Path) -> None:
    repo = seeded_repo(tmp_path, CLEAN_MODULE, CLEAN_TEST)
    result = run_gate(repo, stub(1))
    assert result.returncode == 1
    assert "usage or environment error" in result.stderr
