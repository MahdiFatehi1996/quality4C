"""Behavior of the nightly mutation run (scripts/checks/mutation-nightly.sh).

The pinned mutator runs only where its symlink worker overlays work (ubuntu
CI), so these tests exercise the wiring through the script's MUTATOR seam,
the same convention as tests/test_mutation_pr.py: which flags the script
passes, how each mutator exit code maps to the verdict, and that a failing
suite never reaches mutator. The ratchet half is real: the scratch trees
carry snapshot fixtures under .metrics/mutate, and the gate reads the
committed baseline file through scripts/checks/mutation.py.
"""

import shutil
import subprocess
from pathlib import Path

from test_quality_gate import CLEAN_MODULE, CLEAN_TEST, DEV_ENV, seeded_repo

SNAPSHOTS = Path(__file__).resolve().parent / "fixtures" / "mutate" / "mutate4c"
# engine.edn: 3 killed, 2 survived; report.edn: 4 killed, 1 survived.
TOTAL_SURVIVED = 3
BASELINE = "scripts/checks/mutation-baseline.txt"


def stub(code: int) -> str:
    return f'printf "%s\\n" "$@" > stub-args.txt\nexit {code}'


def run_script(repo: Path, mutator: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "scripts/checks/mutation-nightly.sh", *args],
        cwd=repo,
        env={**DEV_ENV, "MUTATOR": mutator},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def nightly_repo(tmp_path: Path) -> Path:
    """A seeded scratch tree with the mutator snapshots the ratchet aggregates."""

    repo = seeded_repo(tmp_path, CLEAN_MODULE, CLEAN_TEST)
    (repo / ".metrics" / "mutate").mkdir(parents=True)
    for snapshot in SNAPSHOTS.glob("*.edn"):
        shutil.copy(snapshot, repo / ".metrics" / "mutate" / snapshot.name)
    return repo


def write_baseline(repo: Path, count: int | None) -> None:
    """Keep the committed header, set (or clear) the count below it."""

    path = repo / BASELINE
    header = "\n".join(
        line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("#")
    )
    assert header, "the committed baseline file carries the header comment"
    path.write_text(header + "\n" + ("" if count is None else f"{count}\n"), encoding="utf-8")


def test_measure_mode_reports_the_count_and_skips_the_gate(tmp_path: Path) -> None:
    repo = nightly_repo(tmp_path)
    write_baseline(repo, None)  # the committed header-only state

    result = run_script(repo, stub(0), "--measure")

    assert result.returncode == 0, result.stderr
    assert "measure-only" in result.stdout
    assert f"survived={TOTAL_SURVIVED:3d}" in result.stdout
    assert "exceed" not in result.stderr


def test_measure_mode_fails_when_the_suite_fails(tmp_path: Path) -> None:
    repo = nightly_repo(tmp_path)
    write_baseline(repo, None)
    (repo / "tests" / "test_seeded.py").write_text(
        "def test_fails() -> None:\n    assert False\n", encoding="utf-8"
    )

    result = run_script(repo, stub(0), "--measure")

    assert result.returncode == 1
    assert "the test suite failed" in result.stderr
    assert not (repo / "stub-args.txt").exists()


def test_the_gate_passes_mutator_the_full_run_flags(tmp_path: Path) -> None:
    repo = nightly_repo(tmp_path)
    write_baseline(repo, TOTAL_SURVIVED)

    result = run_script(repo, stub(0))

    assert result.returncode == 0, result.stderr
    args = (repo / "stub-args.txt").read_text(encoding="utf-8")
    assert "--mutate-all" in args
    assert "--use-existing-coverage" in args
    assert "--test-command" in args
    assert "--max-workers" in args


def test_the_gate_passes_when_survivors_match_the_baseline(tmp_path: Path) -> None:
    repo = nightly_repo(tmp_path)
    write_baseline(repo, TOTAL_SURVIVED)

    result = run_script(repo, stub(3))

    assert result.returncode == 0, result.stderr
    assert f"survived={TOTAL_SURVIVED:3d}" in result.stdout


def test_the_gate_fails_when_survivors_exceed_the_baseline(tmp_path: Path) -> None:
    repo = nightly_repo(tmp_path)
    write_baseline(repo, TOTAL_SURVIVED - 1)

    result = run_script(repo, stub(3))

    assert result.returncode == 1
    assert f"exceed the ratchet of {TOTAL_SURVIVED - 1}" in result.stderr
    assert f"survived={TOTAL_SURVIVED:3d}" in result.stdout


def test_the_gate_refuses_without_a_baseline_file(tmp_path: Path) -> None:
    repo = nightly_repo(tmp_path)
    (repo / BASELINE).unlink()

    result = run_script(repo, stub(0))

    assert result.returncode == 2
    assert "mutation-baseline.txt" in result.stderr
    assert "--measure" in result.stderr
    assert not (repo / "stub-args.txt").exists()


def test_the_gate_refuses_a_baseline_file_without_a_count(tmp_path: Path) -> None:
    repo = nightly_repo(tmp_path)
    write_baseline(repo, None)

    result = run_script(repo, stub(0))

    assert result.returncode == 2
    assert "no committed baseline" in result.stderr
    assert (repo / "stub-args.txt").exists()  # the run happened; the gate refused after


def test_a_failed_mutator_baseline_blocks_the_run(tmp_path: Path) -> None:
    repo = nightly_repo(tmp_path)
    write_baseline(repo, TOTAL_SURVIVED)

    result = run_script(repo, stub(2))

    assert result.returncode == 2
    assert "the baseline test run failed" in result.stderr
