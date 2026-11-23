from pathlib import Path

from crap4c.discover import is_test_file, iter_source_files, language_of


def _write(root: Path, relative: str, source: str = "void f(void) {}\n") -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return path


def test_c_and_h_files_are_c():
    assert language_of("src/app.c") == "c"
    assert language_of("include/app.h") == "c"
    assert language_of("src/app.cpp") is None
    assert language_of("src/app.cc") is None
    assert language_of("notes.md") is None


def test_c_test_files_are_tests():
    assert is_test_file("app_test.c") is True
    assert is_test_file("test_app.c") is True
    assert is_test_file("src/app.c") is False
    assert is_test_file("app_test.h") is False
    assert is_test_file(Path("tests") / "helper.c") is True
    assert is_test_file(Path("spec") / "app.c") is True
    assert is_test_file(Path("specs") / "app.c") is True
    assert is_test_file(Path("__tests__") / "app.c") is True


def test_walk_finds_c_sources_and_skips_build_and_test_dirs(tmp_path):
    kept = _write(tmp_path, "src/app.c")
    header = _write(tmp_path, "include/app.h")
    for relative in (
        "src/app_test.c",
        "src/test_app.c",
        "tests/helper.c",
        "spec/helper.c",
        "specs/helper.c",
        "__tests__/helper.c",
        "build/generated.c",
        "target/generated.c",
        "out/generated.c",
        "dist/generated.c",
        "vendor/generated.c",
        "coverage/generated.c",
        ".git/generated.c",
        "cmake-build-debug/generated.c",
        ".cache/generated.c",
        "CMakeFiles/generated.c",
        "notes.md",
    ):
        _write(tmp_path, relative)
    assert iter_source_files([tmp_path]) == [header.resolve(), kept.resolve()]


def test_an_explicit_file_is_analyzed_even_when_named(tmp_path):
    named = _write(tmp_path, "src/app.c")
    assert iter_source_files([named]) == [named.resolve()]
    assert iter_source_files([tmp_path / "missing"]) == []


def test_a_project_under_a_test_ancestor_is_analyzed(tmp_path):
    for ancestor in ("tests", "spec", "specs", "__tests__"):
        project = tmp_path / ancestor / "repo"
        source = _write(project, "src/app.c")
        _write(project, "tests/helper.c")
        assert iter_source_files([project]) == [source.resolve()]
        assert is_test_file(project / "src" / "app.c", project) is False
        assert is_test_file(project / "src" / "app_test.c", project) is True
        assert is_test_file(project / "tests" / "helper.c", project) is True


def test_an_explicitly_named_test_file_is_included(tmp_path):
    named = _write(tmp_path, "src/foo_test.c")
    nested = _write(tmp_path, "tests/helper.c")
    assert is_test_file(named, tmp_path) is True
    assert is_test_file(nested, tmp_path) is True
    assert iter_source_files([named]) == [named.resolve()]
    assert iter_source_files([nested]) == [nested.resolve()]
    assert iter_source_files([tmp_path]) == []
    assert iter_source_files([tmp_path / "tests"]) == [nested.resolve()]
