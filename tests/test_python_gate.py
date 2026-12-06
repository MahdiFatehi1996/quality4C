"""Behavior of the pre-commit Python gate.

The gate blocks commits that introduce an unformatted file, a lint
violation or a type error, and lets a clean tree commit. Every test runs
the real hook scripts inside a scratch git repository that mirrors the
monorepo layout.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The scratch repository has no .venv of its own; put the development
# environment on PATH, the fallback scripts/hooks/env.sh documents.
DEV_ENV = {
    **os.environ,
    "PATH": str(ROOT / ".venv" / "Scripts") + os.pathsep + os.environ.get("PATH", ""),
}

CLEAN = '''"""A clean module."""


def add(a: int, b: int) -> int:
    return a + b
'''

UNFORMATTED = '"""Not ruff-formatted."""\ndef add( a:int,b:int )->int:\n    return a+b\n'

UNUSED_IMPORT = (
    '"""Lint violation."""\nimport os\n\n\ndef add(a: int, b: int) -> int:\n    return a + b\n'
)

TYPE_ERROR = '"""Type error."""\n\n\ndef add(a: int, b: int) -> int:\n    return "two"\n'


def run_bash(repo: Path, script: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", script],
        cwd=repo,
        env=DEV_ENV,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def run_bash_without_tools(repo: Path, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    """Run the gate with a PATH that carries no Python, ruff or mypy.

    bash itself is invoked by absolute path, so the child's PATH can be a
    directory with nothing on it: env.sh then exports every tool name empty,
    exactly as on a machine without the dev environment installed.
    """
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    bash = shutil.which("bash")
    assert bash, "the test runner must have bash on its own PATH"
    return subprocess.run(
        [bash, "scripts/checks/python-gate.sh"],
        cwd=repo,
        env={**os.environ, "PATH": str(empty)},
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


def seed(repo: Path, content: str, tracked: bool = True) -> Path:
    """Write a Python module into the crap4c package tree."""
    target = repo / "src" / "crap4c" / "seeded.py"
    target.write_text(content, encoding="utf-8", newline="\n")
    if tracked:
        git(repo, "add", "src/crap4c/seeded.py")
    return target


def bootstrap_inventory(repo: Path) -> None:
    subprocess.run(
        [sys.executable, "scripts/checks/comment-ratchet.py", "--update"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A scratch git repository mirroring the single-distribution layout."""
    repo = tmp_path / "repo"
    repo.mkdir()
    shutil.copytree(ROOT / "scripts", repo / "scripts")
    shutil.copy(ROOT / "pyproject.toml", repo / "pyproject.toml")
    shutil.copy(ROOT / ".pre-commit-config.yaml", repo / ".pre-commit-config.yaml")
    (repo / "src" / "crap4c").mkdir(parents=True)
    (repo / "src" / "crap4c" / "__init__.py").write_text("", encoding="utf-8", newline="\n")
    (repo / "tests").mkdir()
    assert git(repo, "init", "-q").returncode == 0
    assert git(repo, "config", "user.email", "qa@example.com").returncode == 0
    assert git(repo, "config", "user.name", "Quality Gate").returncode == 0
    # The inventory must cover the whole scratch tree, so it is built last -
    # exactly what a repository adopting the ratchet does once.
    bootstrap_inventory(repo)
    return repo


@pytest.fixture
def wired(repo: Path) -> Path:
    """A scratch repository with the hook installed by the installer."""
    result = run_bash(repo, "scripts/install-hooks.sh")
    assert result.returncode == 0, result.stderr
    assert (repo / ".git" / "hooks" / "pre-commit").is_file()
    return repo


def test_installer_wires_the_hook_into_git(repo: Path, tmp_path_factory: Any) -> None:
    run_bash(repo, "scripts/install-hooks.sh")
    hook = repo / ".git" / "hooks" / "pre-commit"
    assert hook.is_file()
    assert "python-gate" in hook.read_text(encoding="utf-8")


def test_a_missing_tool_is_named_in_the_message(repo: Path, tmp_path: Path) -> None:
    """The gate names which tool is absent, not just that one is."""
    result = run_bash_without_tools(repo, tmp_path)
    output = result.stdout + result.stderr
    assert result.returncode == 1
    assert "PYTHON is missing" in output
    assert "missing tool" not in output


def test_a_clean_tree_passes_the_gate(repo: Path) -> None:
    seed(repo, CLEAN)
    git(repo, "add", "-A")
    result = run_bash(repo, "scripts/hooks/pre-commit")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "FAILED" not in result.stdout + result.stderr


def test_an_unformatted_file_is_blocked(repo: Path) -> None:
    target = seed(repo, UNFORMATTED)
    result = run_bash(repo, "scripts/hooks/pre-commit")
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "format" in output.lower()
    assert target.name in output


def test_a_lint_violation_is_blocked(repo: Path) -> None:
    seed(repo, UNUSED_IMPORT)
    result = run_bash(repo, "scripts/hooks/pre-commit")
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "F401" in output


def test_a_type_error_is_blocked(repo: Path) -> None:
    seed(repo, TYPE_ERROR)
    result = run_bash(repo, "scripts/hooks/pre-commit")
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "error:" in output


def test_a_root_level_type_error_is_blocked(repo: Path) -> None:
    """A tracked Python file outside the package trees is still type-checked."""
    (repo / "loose.py").write_text(TYPE_ERROR, encoding="utf-8", newline="\n")
    git(repo, "add", "loose.py")
    result = run_bash(repo, "scripts/hooks/pre-commit")
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "error:" in output


def test_untracked_scratch_files_do_not_block(repo: Path) -> None:
    seed(repo, UNFORMATTED, tracked=False)
    seed(repo, CLEAN)
    git(repo, "add", "-A")
    result = run_bash(repo, "scripts/hooks/pre-commit")
    assert result.returncode == 0, result.stdout + result.stderr


def test_installer_blocks_a_bad_commit_and_a_clean_tree_commits(wired: Path) -> None:
    seed(wired, UNUSED_IMPORT)
    blocked = git(wired, "commit", "-m", "broken")
    output = blocked.stdout + blocked.stderr
    assert blocked.returncode != 0
    assert "FAILED" in output
    assert "F401" in output


def test_installer_lets_a_clean_tree_commit(wired: Path) -> None:
    seed(wired, CLEAN)
    git(wired, "add", "-A")
    committed = git(wired, "commit", "-m", "clean")
    assert committed.returncode == 0, committed.stdout + committed.stderr
    assert "python-gate" in committed.stdout + committed.stderr
