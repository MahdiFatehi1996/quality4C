from pathlib import Path

from crap4c.runners import _cover_c, run_coverage, run_shell


def _write(root: Path, relative: str, source: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return path


def test_run_shell_returns_the_child_status(tmp_path):
    assert run_shell("exit 3", tmp_path) == 3


def test_run_shell_reports_a_failed_start(tmp_path, monkeypatch, capsys):
    def boom(*_args, **_kwargs):
        raise OSError("nope")

    monkeypatch.setattr("crap4c.runners.subprocess.run", boom)
    assert run_shell("exit 3", tmp_path) == 127
    assert "failed to start" in capsys.readouterr().err


def test_an_argument_vector_is_not_a_shell(tmp_path, monkeypatch):
    seen = []

    def fake(command, cwd, shell=False):
        seen.append((command, shell))

        class Done:
            returncode = 0

        return Done()

    monkeypatch.setattr("crap4c.runners.subprocess.run", fake)
    assert run_shell("exit 3", tmp_path) == 0
    assert run_shell(["true", "a;echo pwned"], tmp_path) == 0
    assert seen[0] == ("exit 3", True)
    assert seen[1] == (["true", "a;echo pwned"], False)


def test_an_argument_vector_cannot_run_a_second_command(tmp_path):
    marker = tmp_path / "pwned"
    assert run_shell(["true", f"a;touch {marker}"], tmp_path) == 0
    assert not marker.exists()


def test_a_custom_coverage_command_is_run_at_the_root(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(
        "crap4c.runners.run_shell", lambda command, cwd: seen.append((command, cwd)) or 0
    )
    assert run_coverage(tmp_path, [], "echo custom") == 0
    assert seen == [("echo custom", tmp_path.resolve())]


def test_a_custom_coverage_failure_is_reported(tmp_path, capsys):
    assert run_coverage(tmp_path, [], "exit 9") == 9
    assert "Coverage command exited 9" in capsys.readouterr().err


def test_missing_gcovr_warns_and_leaves_the_report_absent(tmp_path, monkeypatch, capsys):
    source = _write(tmp_path, "src/app.c", "int run(void) { return 1; }\n")
    stale = tmp_path / "target" / "coverage" / "c" / "lcov.info"
    stale.parent.mkdir(parents=True)
    stale.write_text("SF:src/app.c\nDA:1,1\nend_of_record\n", encoding="utf-8")
    commands = []
    monkeypatch.setattr("crap4c.runners.shutil.which", lambda _name: None)
    monkeypatch.setattr(
        "crap4c.runners.run_shell", lambda command, cwd: commands.append(command) or 0
    )
    assert run_coverage(tmp_path, [source], None) == 1
    assert commands == []
    assert not stale.exists()
    assert "gcovr is not installed. C coverage will score 0%." in capsys.readouterr().err


def test_gcovr_runs_the_expected_command_and_prepares_the_report(tmp_path, monkeypatch):
    source = _write(tmp_path, "src/app.c", "int run(void) { return 1; }\n")
    stale = tmp_path / "target" / "coverage" / "c" / "lcov.info"
    stale.parent.mkdir(parents=True)
    stale.write_text("old", encoding="utf-8")
    seen = []
    stale_existed_at_call = []

    def fake(command, cwd):
        seen.append((command, cwd))
        stale_existed_at_call.append(stale.exists())
        stale.write_text("SF:src/app.c\nDA:1,1\nend_of_record\n", encoding="utf-8")
        return 0

    monkeypatch.setattr("crap4c.runners.shutil.which", lambda name: "/bin/gcovr")
    monkeypatch.setattr("crap4c.runners.run_shell", fake)
    assert run_coverage(tmp_path, [source], None) == 0
    assert seen == [
        (["gcovr", "--lcov", "--output", "target/coverage/c/lcov.info"], tmp_path.resolve())
    ]
    assert stale_existed_at_call == [False]
    assert stale.is_file()


def test_a_failed_gcovr_run_is_reported(tmp_path, monkeypatch, capsys):
    source = _write(tmp_path, "src/app.c", "int run(void) { return 1; }\n")
    monkeypatch.setattr("crap4c.runners.shutil.which", lambda name: "/bin/gcovr")
    monkeypatch.setattr("crap4c.runners.run_shell", lambda *_args: 2)
    assert run_coverage(tmp_path, [source], None) == 2
    assert "C coverage exited 2. C coverage will score 0%." in capsys.readouterr().err


def test_no_c_files_skip_coverage(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "crap4c.runners.shutil.which", lambda _name: _fail_if_called()
    )
    markdown = _write(tmp_path, "notes.md", "not source\n")
    assert _cover_c(tmp_path, [markdown]) == 0


def _fail_if_called():
    raise AssertionError("coverage should not be prepared without a C file")
