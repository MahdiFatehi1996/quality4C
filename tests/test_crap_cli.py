import subprocess
import sys
from pathlib import Path

import pytest

from crap4c.cli import main, parse_args, run
from quality4c.options import take as _take
from quality4c.sources import GitStatusError
from quality4c.sources import changed_files as _changed_files
from quality4c.sources import positionals as _positionals


@pytest.fixture(autouse=True)
def do_not_launch_project_coverage(monkeypatch):
    """Keep a mutant from launching coverage against the project under test.

    `run()` falls through into `run_coverage` when a mutant skips the help
    return. That would delete `target/coverage/c/lcov.info` and run gcovr
    against this project.
    """
    monkeypatch.setattr("crap4c.cli.run_coverage", lambda *_args, **_kwargs: None)


def _write(root: Path, relative: str, source: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return path


class _Completed:
    """The bytes-returning shape quality4c.sources.git_status reads."""

    def __init__(self, returncode: int, stdout: bytes, stderr: bytes = b"") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def _git_status(root: Path, status: str):
    def fake(args, **_kwargs):
        if "rev-parse" in args:
            return _Completed(0, f"{root.resolve()}\n".encode("utf-8"))
        return _Completed(0, status.encode("utf-8"))

    return fake


CHOOSE = "int choose(int x) {\n  return x ? 1 : 0;\n}\n"


def test_project_snapshot_has_the_upstream_shape(tmp_path, capsys):
    _write(tmp_path, "src/demo/core.c", CHOOSE)
    _write(
        tmp_path,
        "include/util.h",
        "static inline int clamp(int x) {\n"
        "  if (x < 0) return 0;\n"
        "  return x;\n"
        "}\n"
        "int util_prototype(int x);\n",
    )
    _write(tmp_path, "src/a/one.c", "static int helper(void) { return 1; }\n")
    _write(tmp_path, "src/b/two.c", "static int helper(void) { return 1; }\n")
    _write(tmp_path, "src/demo/core_test.c", "int should_skip(void) { return 1; }\n")
    _write(tmp_path, "src/test_extra.c", "int also_skipped(void) { return 1; }\n")
    _write(tmp_path, "notes.md", "not source\n")

    assert run(["--root", str(tmp_path), "--no-coverage"]) == 0
    out = capsys.readouterr().out
    assert "CRAP Report" in out
    assert "Languages: c" in out
    assert "N/A" in out
    assert "choose" in out
    assert "clamp" in out

    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert text.startswith("{:entries [")
    assert ':name "choose"' in text
    assert ':namespace "demo.core"' in text
    assert ":complexity 2" in text
    assert ":coverage nil" in text
    assert ":crap nil" in text
    assert ':name "clamp"' in text
    assert ':namespace "include.util"' in text
    assert ':namespace "a.one"' in text and ':name "helper"' in text
    assert ':namespace "b.two"' in text and ':name "helper"' in text
    assert "should_skip" not in text
    assert "also_skipped" not in text
    assert "util_prototype" not in text


def test_existing_coverage_feeds_the_snapshot(tmp_path, capsys):
    _write(tmp_path, "src/demo/core.c", CHOOSE)
    lcov = tmp_path / "target" / "coverage" / "c" / "lcov.info"
    lcov.parent.mkdir(parents=True)
    lcov.write_text(
        "SF:src/demo/core.c\nDA:1,1\nDA:2,1\nDA:3,1\nend_of_record\n",
        encoding="utf-8",
    )
    assert run(["--root", str(tmp_path), "--use-existing-coverage"]) == 0
    out = capsys.readouterr().out
    assert "100.0%" in out
    assert "2.0" in out
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ":coverage 100.0" in text
    assert ":crap 2.0" in text


def test_half_coverage_matches_the_worked_example(tmp_path, capsys):
    _write(
        tmp_path,
        "src/demo/grade.c",
        "int grade(int x) {\n  if (x > 90 && x <= 100) {\n    return 1;\n  }\n  return 0;\n}\n",
    )
    lcov = tmp_path / "target" / "coverage" / "c" / "lcov.info"
    lcov.parent.mkdir(parents=True)
    lcov.write_text("SF:src/demo/grade.c\nDA:2,1\nDA:3,0\nend_of_record\n", encoding="utf-8")
    assert run(["--root", str(tmp_path), "--use-existing-coverage"]) == 0
    out = capsys.readouterr().out
    assert "50.0%" in out
    assert "4.1" in out
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ":complexity 3" in text
    assert ":coverage 50.0" in text
    assert ":crap 4.125" in text


def test_a_function_absent_from_the_bundle_scores_zero(tmp_path, capsys):
    _write(tmp_path, "src/covered.c", "int covered(void) { return 1; }\n")
    _write(tmp_path, "src/untested.c", "int untested(int x) { return x ? 1 : 0; }\n")
    _write(
        tmp_path,
        "src/mixed.c",
        "int first(void) { return 1; }\nint second(int x) { if (x) return 1; return 0; }\n",
    )
    lcov = tmp_path / "target" / "coverage" / "c" / "lcov.info"
    lcov.parent.mkdir(parents=True)
    lcov.write_text(
        "SF:src/covered.c\nDA:1,1\nend_of_record\nSF:src/mixed.c\nDA:1,1\nend_of_record\n",
        encoding="utf-8",
    )
    assert run(["--root", str(tmp_path), "--use-existing-coverage"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ':name "covered"' in text
    assert ":coverage 100.0" in text
    assert ':name "untested"' in text
    assert ':name "second"' in text
    assert text.count(":coverage 0.0") == 2
    assert ":crap 6.0" in text
    out = capsys.readouterr().out
    assert "0.0%" in out


def test_threshold_exits_when_the_worst_score_is_too_high(tmp_path):
    _write(tmp_path, "src/demo/core.c", CHOOSE)
    lcov = tmp_path / "target" / "coverage" / "c" / "lcov.info"
    lcov.parent.mkdir(parents=True)
    lcov.write_text("SF:src/demo/core.c\nDA:1,0\nDA:2,0\nend_of_record\n", encoding="utf-8")
    assert run(["--root", str(tmp_path), "--use-existing-coverage", "--threshold", "1"]) == 2
    assert run(["--root", str(tmp_path), "--use-existing-coverage", "--threshold", "6"]) == 0


def test_threshold_with_no_scores_does_not_call_max_on_an_empty_list(tmp_path):
    _write(tmp_path, "src/demo/core.c", CHOOSE)
    assert run(["--root", str(tmp_path), "--no-coverage", "--threshold", "1"]) == 0


def test_no_source_files_is_not_an_error(tmp_path, capsys):
    _write(tmp_path, "src/app.c", "int run(void) { return 1; }\n")
    _write(tmp_path, "notes.md", "not source\n")
    assert run(["--root", str(tmp_path), "--no-coverage", "notes.md"]) == 0
    assert "No source files" in capsys.readouterr().out


def test_help_and_unknown_option(capsys):
    assert run(["--help"]) == 0
    help_text = capsys.readouterr().out
    assert "Usage: crap4c" in help_text
    assert "uml-viewer" in help_text
    assert "cmake-build-*" in help_text
    assert "test_*.c" in help_text
    assert "gcovr" in help_text
    assert run(["--not-an-option"]) == 1
    assert run(["--root"]) == 1
    assert run(["--threshold", "nope"]) == 1
    assert run(["--no-coverage", "--coverage-command", "true"]) == 1


def test_selects_directories_filters_and_changed_files(tmp_path, monkeypatch, capsys):
    _write(tmp_path, "src/demo/core.c", CHOOSE)
    _write(tmp_path, "src/ui/view.c", "int view(void) { return 1; }\n")
    _write(tmp_path, "notes.md", "not source\n")
    assert run(["--root", str(tmp_path), "--no-coverage", "--source-root", "src"]) == 0
    assert run(["--root", str(tmp_path), "--no-coverage", "src"]) == 0
    assert run(["--root", str(tmp_path), "--no-coverage", "src/demo/core.c", "core"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ':name "choose"' in text
    assert '"view"' not in text
    assert run(["--root", str(tmp_path), "--no-coverage", "ui"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert '"view"' in text
    assert '"choose"' not in text
    assert run(["--root", str(tmp_path), "--no-coverage", "notes.md"]) == 0
    assert "No source files" in capsys.readouterr().out

    monkeypatch.setattr(
        "quality4c.sources.subprocess.run",
        _git_status(tmp_path, " M src/demo/core.c\0"),
    )
    assert run(["--root", str(tmp_path), "--no-coverage", "--changed"]) == 0
    assert ':name "choose"' in (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")

    monkeypatch.setattr(
        "quality4c.sources.subprocess.run",
        lambda *_args, **_kwargs: _Completed(128, "", "fatal: not a git repository"),
    )
    assert run(["--root", str(tmp_path), "--no-coverage", "--changed"]) == 128
    captured = capsys.readouterr()
    assert "not a git repository" in captured.err
    assert "No source files" not in captured.out


def test_run_asks_for_coverage_when_it_is_enabled(tmp_path, monkeypatch):
    _write(tmp_path, "src/demo/core.c", CHOOSE)
    called = []
    monkeypatch.setattr("crap4c.cli.run_coverage", lambda *args: called.append(args))
    assert run(["--root", str(tmp_path), "--coverage-command", "true"]) == 0
    assert called


def test_empty_option_value_is_rejected():
    with pytest.raises(ValueError, match="requires a value"):
        _take(["ok", "--opt", ""], 1, "--opt")
    with pytest.raises(ValueError, match="requires a value"):
        _take(["--opt", "-1"], 0, "--opt")


def test_parse_args_reads_the_process_arguments_after_the_program(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["crap4c", "--threshold", "5"])
    options = parse_args()
    assert options.threshold == 5.0
    assert options.positionals == []
    assert options.action == "analyze"


def test_flags_that_only_store_a_boolean():
    assert parse_args(["--use-existing-coverage"]).use_existing_coverage is True
    assert parse_args(["--changed"]).changed is True
    assert parse_args(["--no-coverage"]).no_coverage is True
    conflict = parse_args(["--no-coverage", "--coverage-command", "true"])
    assert conflict.exit_code == 1


def test_changed_files_follow_git_status(tmp_path, monkeypatch, capsys):
    seen = {}
    named = tmp_path / "x"
    named.write_text("x", encoding="utf-8")
    keep = tmp_path / "sources" / "keep.c"
    keep.parent.mkdir()
    keep.write_text("int keep(void) { return 1; }\n", encoding="utf-8")

    def fake(args, **kwargs):
        seen["args"] = args
        seen.update(kwargs)
        if "rev-parse" in args:
            return _Completed(0, f"{tmp_path.resolve()}\n".encode("utf-8"))
        return _Completed(0, " M x\0?? sources/keep.c\0".encode("utf-8"))

    monkeypatch.setattr("quality4c.sources.subprocess.run", fake)
    found = _changed_files(tmp_path)
    assert seen["check"] is False
    assert seen["capture_output"] is True
    assert "-z" in seen["args"]
    assert "--no-renames" in seen["args"]
    assert "--untracked-files=all" in seen["args"]
    assert found == [named.resolve(), keep.resolve()]

    monkeypatch.setattr(
        "quality4c.sources.subprocess.run",
        lambda *_a, **_k: _Completed(1, b"", "git failed".encode("utf-8")),
    )
    with pytest.raises(GitStatusError, match="git failed") as failed:
        _changed_files(tmp_path)
    assert failed.value.code == 1
    assert capsys.readouterr().err == ""

    monkeypatch.setattr(
        "quality4c.sources.subprocess.run",
        lambda *_a, **_k: _Completed(128, b"", b""),
    )
    with pytest.raises(GitStatusError, match="git status failed") as silent:
        _changed_files(tmp_path)
    assert silent.value.code == 128


def test_relative_paths_are_resolved_under_the_project_root(tmp_path):
    _write(tmp_path, "src/demo/core.c", CHOOSE)
    existing, filters = _positionals(tmp_path, ["src/demo/core.c"])
    assert existing == [(tmp_path / "src/demo/core.c").resolve()]
    assert filters == []
    assert run(["--root", str(tmp_path), "--no-coverage", "src/demo/core.c"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ':name "choose"' in text
    assert "parse_args" not in text


def test_changed_selection_ignores_files_git_did_not_name(tmp_path, monkeypatch, capsys):
    _write(tmp_path, "src/kept.c", "int kept(void) { return 1; }\n")
    _write(tmp_path, "src/other.c", "int other(void) { return 1; }\n")

    monkeypatch.setattr(
        "quality4c.sources.subprocess.run",
        _git_status(tmp_path, "?? src/kept.c\0"),
    )
    assert run(["--root", str(tmp_path), "--no-coverage", "--changed"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ':name "kept"' in text
    assert "other" not in text
    assert "No source files" not in capsys.readouterr().out


def test_a_failed_coverage_command_ignores_a_stale_report(tmp_path, monkeypatch):
    _write(tmp_path, "src/demo/core.c", CHOOSE)
    lcov = tmp_path / "target" / "coverage" / "c" / "lcov.info"
    lcov.parent.mkdir(parents=True)
    lcov.write_text(
        "SF:src/demo/core.c\nDA:1,1\nDA:2,1\nDA:3,1\nend_of_record\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("crap4c.cli.run_coverage", lambda *_args, **_kwargs: 3)
    assert run(["--root", str(tmp_path), "--coverage-command", "exit 3", "src/demo/core.c"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ":coverage 0.0" in text
    assert ":crap 6.0" in text

    monkeypatch.setattr("crap4c.cli.run_coverage", lambda *_args, **_kwargs: 0)
    assert run(["--root", str(tmp_path), "--coverage-command", "true", "src/demo/core.c"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ":coverage 100.0" in text


def test_changed_files_from_a_real_git_status(tmp_path):
    _git = ["git", "-C", str(tmp_path)]
    subprocess.run([*_git, "init"], check=True, capture_output=True)
    subprocess.run([*_git, "config", "user.email", "t@example.com"], check=True)
    subprocess.run([*_git, "config", "user.name", "t"], check=True)
    keep = tmp_path / "keep.c"
    keep.write_text("int keep(void) { return 1; }\n", encoding="utf-8")
    subprocess.run([*_git, "add", "keep.c"], check=True)
    subprocess.run([*_git, "commit", "-m", "init"], check=True, capture_output=True)
    keep.unlink()
    cafe = tmp_path / "café.c"
    cafe.write_text("int cafe(void) { return 1; }\n", encoding="utf-8")
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    (fresh / "new.c").write_text("int new_one(void) { return 1; }\n", encoding="utf-8")

    assert run(["--root", str(tmp_path), "--no-coverage", "--changed"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ':name "cafe"' in text
    assert ':name "new_one"' in text
    assert "keep" not in text

    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "inside.c").write_text("int inside(void) { return 1; }\n", encoding="utf-8")
    (tmp_path / "outside.c").write_text("int outside(void) { return 1; }\n", encoding="utf-8")
    assert run(["--root", str(pkg), "--no-coverage", "--changed"]) == 0
    nested = (pkg / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ':name "inside"' in nested
    assert "outside" not in nested
    assert "cafe" not in nested
    assert "new_one" not in nested


def test_changed_outside_a_repository_returns_gits_status(tmp_path, capsys):
    _write(tmp_path, "src/app.c", "int run(void) { return 1; }\n")
    code = run(["--root", str(tmp_path), "--no-coverage", "--changed"])
    assert code != 0
    captured = capsys.readouterr()
    assert "No source files" not in captured.out
    assert captured.err.strip()


def test_main_exits_with_the_status(monkeypatch):
    monkeypatch.setattr("crap4c.cli.run", lambda _argv=None: 4)
    try:
        main(["--help"])
    except SystemExit as exc:
        assert exc.code == 4
    else:
        raise AssertionError("main did not exit")


def test_module_entry_point_calls_main(monkeypatch):
    import runpy

    called = {}
    monkeypatch.setattr("crap4c.cli.main", lambda: called.setdefault("ran", True))
    runpy.run_module("crap4c.__main__", run_name="__main__")
    assert called["ran"] is True


def test_no_coverage_and_existing_coverage_do_not_run_the_producer(tmp_path, monkeypatch):
    _write(tmp_path, "src/demo/core.c", CHOOSE)
    lcov = tmp_path / "target" / "coverage" / "c" / "lcov.info"
    lcov.parent.mkdir(parents=True)
    lcov.write_text("SF:src/demo/core.c\nDA:1,1\nend_of_record\n", encoding="utf-8")

    def boom(*_args, **_kwargs):
        raise AssertionError("coverage producer must not run")

    monkeypatch.setattr("crap4c.cli.run_coverage", boom)
    assert run(["--root", str(tmp_path), "--no-coverage"]) == 0
    assert run(["--root", str(tmp_path), "--use-existing-coverage"]) == 0


def test_a_project_under_a_tests_ancestor_analyzes_sources(tmp_path, capsys):
    project = tmp_path / "tests" / "repo"
    _write(project, "src/demo/core.c", CHOOSE)
    _write(project, "tests/helper.c", "int helper(void) { return 1; }\n")
    assert run(["--root", str(project), "--no-coverage"]) == 0
    out = capsys.readouterr().out
    assert "No source files" not in out
    text = (project / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ':name "choose"' in text
    assert '"helper"' not in text


def test_an_explicitly_named_test_file_is_analyzed(tmp_path):
    _write(tmp_path, "src/demo/core.c", CHOOSE)
    _write(tmp_path, "src/foo_test.c", "int foo(void) { return 1; }\n")
    assert run(["--root", str(tmp_path), "--no-coverage"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ':name "choose"' in text
    assert '"foo"' not in text

    assert run(["--root", str(tmp_path), "--no-coverage", "src/foo_test.c"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ':name "foo"' in text
    assert '"choose"' not in text


def test_changed_skips_generated_and_test_directories(tmp_path, monkeypatch, capsys):
    project = tmp_path / "tests" / "repo"
    _write(project, "src/demo/core.c", CHOOSE)
    skipped = [
        "build/gen.c",
        "target/gen.c",
        "out/gen.c",
        "dist/gen.c",
        "vendor/gen.c",
        "coverage/gen.c",
        ".metrics/gen.c",
        "cmake-build-debug/gen.c",
        ".cache/gen.c",
        "CMakeFiles/gen.c",
        "tests/helper.c",
    ]
    for relative in skipped:
        _write(project, relative, "int gen(void) { return 1; }\n")
    status = " M src/demo/core.c\0" + "".join(f" M {item}\0" for item in skipped)
    monkeypatch.setattr("quality4c.sources.subprocess.run", _git_status(project, status))
    assert run(["--root", str(project), "--no-coverage", "--changed"]) == 0
    out = capsys.readouterr().out
    assert "No source files" not in out
    text = (project / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ':name "choose"' in text
    assert '"gen"' not in text
    assert '"helper"' not in text


def test_missing_gcovr_does_not_reuse_a_stale_lcov(tmp_path, monkeypatch, capsys):
    from crap4c.runners import run_coverage

    _write(tmp_path, "src/demo/core.c", CHOOSE)
    stale = tmp_path / "coverage" / "lcov.info"
    stale.parent.mkdir(parents=True)
    stale.write_text(
        "SF:src/demo/core.c\nDA:1,1\nDA:2,1\nDA:3,1\nend_of_record\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("crap4c.cli.run_coverage", run_coverage)
    monkeypatch.setattr("crap4c.runners.shutil.which", lambda _name: None)
    assert run(["--root", str(tmp_path), "src/demo/core.c"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ":coverage 0.0" in text
    assert ":crap 6.0" in text
    assert "gcovr is not installed" in capsys.readouterr().err


def test_failed_gcovr_does_not_reuse_a_stale_lcov(tmp_path, monkeypatch, capsys):
    from crap4c.runners import run_coverage

    _write(tmp_path, "src/demo/core.c", CHOOSE)
    stale = tmp_path / "coverage" / "lcov.info"
    stale.parent.mkdir(parents=True)
    stale.write_text(
        "SF:src/demo/core.c\nDA:1,1\nDA:2,1\nDA:3,1\nend_of_record\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("crap4c.cli.run_coverage", run_coverage)
    monkeypatch.setattr("crap4c.runners.shutil.which", lambda _name: "/bin/gcovr")
    monkeypatch.setattr("crap4c.runners.run_shell", lambda *_args: 2)
    assert run(["--root", str(tmp_path), "src/demo/core.c"]) == 0
    text = (tmp_path / ".metrics" / "crap.edn").read_text(encoding="utf-8")
    assert ":coverage 0.0" in text
    assert ":crap 6.0" in text
    assert "C coverage exited 2" in capsys.readouterr().err
