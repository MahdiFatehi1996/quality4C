"""Behavior of the pre-push quality gate.

The gate blocks pushes that fail the test suite, carry a function whose
CRAP score reaches the limit, or duplicate a block at or above the
duplication threshold, and lets a clean tree through. The violation tests
run the real gate script (scripts/checks/quality.sh) with the real pinned
crapper and dryer on a scratch tree; the integration test runs it on this
repository itself.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The scratch repositories have no .venv of their own; put the development
# environment on PATH, the fallback scripts/hooks/env.sh documents.
DEV_ENV = {
    **os.environ,
    "PATH": str(ROOT / ".venv" / "Scripts") + os.pathsep + os.environ.get("PATH", ""),
}

CLEAN_MODULE = (
    '"""A clean module."""\n\n\ndef add(left: int, right: int) -> int:\n    return left + right\n'
)
CLEAN_TEST = (
    "from crap4c.seeded import add\n\n\ndef test_add() -> None:\n    assert add(1, 2) == 3\n"
)

# grade is never called, so its lines go uncovered and its CRAP score passes
# the limit: CRAP = CC² × (1 − coverage)³ + CC = 16 + 4 with four branches.
CRAP_MODULE = (
    '"""A branchy function the suite never calls."""\n\n\n'
    "def grade(score: int) -> str:\n"
    '    if score >= 90:\n        return "A"\n'
    '    if score >= 80:\n        return "B"\n'
    '    if score >= 70:\n        return "C"\n'
    '    return "F"\n'
)
CRAP_TEST = (
    "import crap4c.seeded\n\n\ndef test_imported() -> None:\n    assert crap4c.seeded is not None\n"
)

# Two structurally identical functions: every branch is covered, so the CRAP
# gate passes and only the duplication gate can block.
DUP_BODY = (
    "def {name}(values):\n"
    "    total = 0\n"
    "    for value in values:\n"
    "        if value % 2 == 0:\n"
    "            total += value * 2\n"
    "        elif value % 3 == 0:\n"
    "            total += value * 3\n"
    "        else:\n"
    "            total += value\n"
    "    if total > 100:\n"
    "        total = total - 100\n"
    "    while total < 0:\n"
    "        total = total + 1\n"
    "    return total\n"
)
DUP_MODULE = (
    '"""Two identical functions."""\n\n\n'
    + DUP_BODY.format(name="alpha")
    + "\n\n"
    + DUP_BODY.format(name="beta")
)
DUP_TEST = (
    "from crap4c.seeded import alpha, beta\n\n\n"
    "def test_all_branches() -> None:\n"
    "    assert alpha([2]) == 4\n"
    "    assert alpha([3]) == 9\n"
    "    assert alpha([5]) == 5\n"
    "    assert alpha([60, 60]) == 140\n"
    "    assert alpha([-5]) == 0\n"
    "    assert beta([2]) == 4\n"
)

FAILING_TEST = "def test_fails() -> None:\n    assert False\n"


def run_bash(repo: Path, script: str, **environment: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", script],
        cwd=repo,
        env={**DEV_ENV, **environment},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        env=DEV_ENV,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def bootstrap_inventory(repo: Path) -> None:
    """Give a scratch tree an inventory matching its own comments."""
    subprocess.run(
        [sys.executable, "scripts/checks/comment-ratchet.py", "--update"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )


def seeded_repo(tmp_path: Path, module: str, test_source: str) -> Path:
    """A scratch tree with the single-distribution layout and one seeded module."""
    repo = tmp_path / "repo"
    repo.mkdir()
    shutil.copytree(ROOT / "scripts", repo / "scripts")
    shutil.copy(ROOT / "pyproject.toml", repo / "pyproject.toml")
    package = repo / "src" / "crap4c"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8", newline="\n")
    (package / "seeded.py").write_text(module, encoding="utf-8", newline="\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_seeded.py").write_text(test_source, encoding="utf-8", newline="\n")
    bootstrap_inventory(repo)
    return repo


@pytest.fixture
def plain_repo(tmp_path: Path) -> Path:
    """A scratch git repository with only the hook scripts."""
    repo = tmp_path / "repo"
    repo.mkdir()
    shutil.copytree(ROOT / "scripts", repo / "scripts")
    assert git(repo, "init", "-q").returncode == 0
    bootstrap_inventory(repo)
    return repo


def test_the_installer_wires_the_pre_push_hook(plain_repo: Path) -> None:
    result = run_bash(plain_repo, "scripts/install-hooks.sh")
    assert result.returncode == 0, result.stderr
    hook = plain_repo / ".git" / "hooks" / "pre-push"
    assert hook.is_file()
    text = hook.read_text(encoding="utf-8")
    assert "python-gate.sh" in text
    assert "quality.sh" in text


def test_a_clean_scratch_tree_passes_the_gate(tmp_path: Path) -> None:
    repo = seeded_repo(tmp_path, CLEAN_MODULE, CLEAN_TEST)
    result = run_bash(repo, "scripts/checks/quality.sh")
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert "[quality] OK" in output


def test_a_failing_suite_blocks_the_gate(tmp_path: Path) -> None:
    repo = seeded_repo(tmp_path, CLEAN_MODULE, FAILING_TEST)
    result = run_bash(repo, "scripts/checks/quality.sh")
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "the test suite failed" in output


def test_a_crap_violation_blocks_the_gate(tmp_path: Path) -> None:
    repo = seeded_repo(tmp_path, CRAP_MODULE, CRAP_TEST)
    result = run_bash(repo, "scripts/checks/quality.sh")
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert "CRAP" in output
    assert "grade" in output


def test_a_duplicate_blocks_the_gate(tmp_path: Path) -> None:
    repo = seeded_repo(tmp_path, DUP_MODULE, DUP_TEST)
    result = run_bash(repo, "scripts/checks/quality.sh")
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert "DUPLICATE" in output
    assert "duplication gate failed" in output


def test_a_crashed_dryer_blocks_the_gate(tmp_path: Path) -> None:
    """A dryer that dies without a report is no pass: no evidence, no pass.

    dryer exits 0 when it reports, so a nonzero exit means the duplication
    check never ran; the gate must fail and name the cause, not let a
    crashed tool pass silently.
    """
    repo = seeded_repo(tmp_path, CLEAN_MODULE, CLEAN_TEST)
    result = run_bash(repo, "scripts/checks/quality.sh", DRYER="echo crashed >&2\nexit 1")
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert "dryer exited 1" in output
    assert "duplication gate failed" in output


@pytest.mark.gate
def test_this_repository_passes_the_full_gate() -> None:
    result = run_bash(ROOT, "scripts/checks/quality.sh")
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert "[quality] OK" in output


def test_pre_push_hook_runs_both_stages(tmp_path: Path, monkeypatch: Any) -> None:
    """The hook aggregates both stages: a failing fast gate blocks the push."""
    repo = tmp_path / "repo"
    repo.mkdir()
    shutil.copytree(ROOT / "scripts", repo / "scripts")
    shutil.copy(ROOT / "pyproject.toml", repo / "pyproject.toml")
    (repo / "src").mkdir()
    # A tracked Python file outside any package keeps the fast gate's mypy
    # stage from finding nothing; an unformatted file fails stage 1.
    (repo / "src" / "scratch.py").write_text(
        "def add( a:int )->int:\n    return a\n", encoding="utf-8"
    )
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    result = run_bash(repo, "scripts/hooks/pre-push")
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "pre-push] FAILED" in output
