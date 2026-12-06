"""The comment ratchet gates comments the way the other gates gate code.

Each test drives scripts/checks/comment-ratchet.py the way the fast gate
does (subprocess, exit code, stderr) against a scratch repository, with
the committed inventory and checker copied in. What is asserted is the
external behavior a developer sees: a new comment fails with a
justification pointer, an updated inventory passes, and a stale row fails.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PYTHON = sys.executable


def make_repo(tmp_path: Path, inventory: str | None = None) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    shutil.copytree(ROOT / "scripts", repo / "scripts")
    if inventory is not None:
        (repo / "scripts" / "checks" / "comment-inventory.txt").write_text(inventory)
    (repo / "pkg").mkdir()
    (repo / "pkg" / "__init__.py").write_text("")
    return repo


def run_ratchet(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [PYTHON, "scripts/checks/comment-ratchet.py", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )


def inventory_row(file: str, text: str) -> str:
    """The inventory row the checker itself would produce for one comment."""
    import hashlib
    import re

    normalized = re.sub(r"\s+", " ", text.strip()).lower()
    sha = hashlib.sha1(f"{file}:{normalized}".encode()).hexdigest()[:12]
    return f"{file}\t{sha}\tdecision"


def test_a_new_comment_fails_until_it_earns_its_place(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, inventory="")
    (repo / "pkg" / "thing.py").write_text("x = 1  # why does this exist\n")

    result = run_ratchet(repo)

    assert result.returncode != 0
    assert "new comment: pkg/thing.py" in result.stderr
    assert "comment-inventory.txt" in result.stderr


def test_an_inventoried_comment_passes(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, inventory="")
    (repo / "pkg" / "thing.py").write_text("x = 1  # records the one decision the code cannot\n")
    updated = run_ratchet(repo, "--update")
    assert updated.returncode == 0

    result = run_ratchet(repo)

    assert result.returncode == 0, result.stderr
    rows = (repo / "scripts" / "checks" / "comment-inventory.txt").read_text()
    # A new row is pending until a reviewer edits it; the check still passes.
    assert re.search(r"pkg/thing\.py\t\w+\tpending", rows)


def test_a_deleted_comment_leaves_a_stale_row(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, inventory="")
    thing = repo / "pkg" / "thing.py"
    thing.write_text("x = 1  # temporary witness\n")
    assert run_ratchet(repo, "--update").returncode == 0

    thing.write_text("x = 1\n")
    result = run_ratchet(repo)

    assert result.returncode != 0
    assert "stale inventory row: pkg/thing.py" in result.stderr


def test_an_updated_row_keeps_its_reviewed_category(tmp_path: Path) -> None:
    comment = "# the exit codes are the tool's contract"
    file = "pkg/thing.py"
    repo = make_repo(tmp_path, inventory=f"{inventory_row(file, comment)}\n")
    (repo / "pkg" / "thing.py").write_text(f"x = 1  {comment}\n")

    # The copied scripts bring their own comments; --update admits them as
    # pending while the reviewed row keeps its category.
    assert run_ratchet(repo, "--update").returncode == 0

    result = run_ratchet(repo)

    assert result.returncode == 0, result.stderr
    rows = (repo / "scripts" / "checks" / "comment-inventory.txt").read_text()
    assert inventory_row(file, comment) in rows


def test_this_repository_passes_the_ratchet() -> None:
    result = run_ratchet(ROOT)

    assert result.returncode == 0, result.stderr
