from crap4c.coverage import (
    CoverageBundle,
    coverage_percent,
    load_bundle,
    normalize_path,
    parse_lcov,
    percent_for_range,
)
from crap4c.model import Function


def function(**kwargs):
    defaults = dict(
        name="choose",
        namespace="demo.core",
        complexity=2,
        start_line=3,
        end_line=5,
        path="src/demo/core.c",
        language="c",
    )
    defaults.update(kwargs)
    return Function(**defaults)


def test_normalize_path_strips_url_and_dot_prefixes():
    assert normalize_path("file:./src//demo/core.c") == "src/demo/core.c"
    assert normalize_path("%2E%2Fsrc%2Fcore.c") == "src/core.c"


def test_parse_lcov_reads_da_records():
    parsed = parse_lcov(
        "TN:\n"
        "SF:src/demo/core.c\n"
        "DA:3,1\n"
        "DA:4,0\n"
        "DA:9,3,checksum\n"
        "end_of_record\n"
    )
    assert parsed["src/demo/core.c"] == {3: (1, 1), 4: (0, 1), 9: (1, 1)}


def test_lcov_keeps_a_file_that_has_no_end_record():
    parsed = parse_lcov("SF:a.c\nDA:1,1\nSF:b.c\nDA:2,0\n")
    assert parsed["a.c"][1] == (1, 1)
    assert parsed["b.c"][2] == (0, 1)


def test_function_coverage_is_the_share_of_hit_lines():
    text = "SF:src/demo/core.c\nDA:3,1\nDA:4,0\nDA:9,3\nend_of_record\n"
    bundle = CoverageBundle(lcov=parse_lcov(text))
    assert bundle.percent_for(function(start_line=3, end_line=4)) == 50.0
    assert bundle.percent_for(function(start_line=9, end_line=9)) == 100.0


def test_a_function_absent_from_the_report_is_none():
    text = "SF:src/demo/core.c\nDA:3,1\nDA:4,0\nend_of_record\n"
    bundle = CoverageBundle(lcov=parse_lcov(text))
    assert bundle.percent_for(function(path="src/missing.c")) is None
    assert bundle.percent_for(function(start_line=30, end_line=40)) == 0.0


def test_an_empty_bundle_is_none():
    assert CoverageBundle().percent_for(function()) is None


def test_coverage_percent_is_zero_when_there_is_nothing_to_count():
    assert coverage_percent(0, 0) == 0.0
    assert percent_for_range({}, 1, 3) == 0.0
    assert percent_for_range({1: (1, 1)}, 4, 5) == 0.0
    assert percent_for_range(None, 1, 3) is None


def test_suffix_lookup_finds_a_report_keyed_by_a_longer_path():
    bundle = CoverageBundle(lcov={"proj/src/demo/core.c": {3: (1, 1), 4: (0, 1)}})
    assert bundle.percent_for(function(start_line=3, end_line=4)) == 50.0


def test_exact_key_wins_over_a_suffix():
    bundle = CoverageBundle(
        lcov={
            "a/b/main.c": {1: (1, 1)},
            "b/main.c": {1: (0, 1)},
        }
    )
    assert bundle.percent_for(function(path="b/main.c", start_line=1, end_line=1)) == 0.0
    assert bundle.percent_for(function(path="a/b/main.c", start_line=1, end_line=1)) == 100.0


def test_a_short_file_does_not_take_a_longer_files_coverage():
    bundle = CoverageBundle(lcov={"a/b/main.c": {1: (1, 1)}})
    bundle.bind_sources(["b/main.c", "a/b/main.c"])
    short = function(path="b/main.c", start_line=1, end_line=1)
    long = function(path="a/b/main.c", start_line=1, end_line=1)
    assert bundle.percent_for(short) is None
    assert bundle.percent_for(long) == 100.0


def test_a_short_report_key_matches_one_longer_source():
    bundle = CoverageBundle(lcov={"main.c": {1: (1, 1)}})
    bundle.bind_sources(["cmd/main.c"])
    assert bundle.percent_for(function(path="cmd/main.c", start_line=1, end_line=1)) == 100.0


def test_load_bundle_merges_both_coverage_directories(tmp_path):
    target = tmp_path / "target" / "coverage" / "c" / "lcov.info"
    target.parent.mkdir(parents=True)
    target.write_text("SF:src/a.c\nDA:1,1\nend_of_record\n", encoding="utf-8")
    coverage = tmp_path / "coverage" / "lcov.info"
    coverage.parent.mkdir(parents=True)
    coverage.write_text("SF:src/b.c\nDA:2,0\nend_of_record\n", encoding="utf-8")
    bundle = load_bundle(tmp_path)
    assert bundle.percent_for(function(path="src/a.c", start_line=1, end_line=1)) == 100.0
    assert bundle.percent_for(function(path="src/b.c", start_line=2, end_line=2)) == 0.0


def test_load_bundle_on_an_empty_tree_has_no_report(tmp_path):
    bundle = load_bundle(tmp_path)
    assert bundle.lcov == {}
    assert bundle.percent_for(function()) is None


def test_analyze_scores_an_unmentioned_function_zero_and_sorts_it_first(tmp_path):
    from crap4c.analyze import analyze_files

    low = tmp_path / "low.c"
    high = tmp_path / "high.c"
    body = "int {name}(int x) {{ if (x) return 1; return 0; }}\n"
    low.write_text(body.format(name="low"), encoding="utf-8")
    high.write_text(body.format(name="high"), encoding="utf-8")
    bundle = CoverageBundle(lcov={"low.c": {1: (1, 1)}})
    entries = analyze_files([low, high], tmp_path, bundle)
    assert [(entry.name, entry.coverage, entry.crap) for entry in entries] == [
        ("high", 0.0, 6.0),
        ("low", 100.0, 2.0),
    ]
    unscored = analyze_files([high], tmp_path, None)
    assert unscored[0].coverage is None
    assert unscored[0].crap is None


def test_analyze_skips_non_c_files_and_keeps_outside_paths(tmp_path):
    from crap4c.analyze import analyze_files

    notes = tmp_path / "notes.md"
    notes.write_text("not source\n", encoding="utf-8")
    assert analyze_files([notes], tmp_path, None) == []
    outside = tmp_path / "board.c"
    outside.write_text("int place(void) { return 1; }\n", encoding="utf-8")
    entries = analyze_files([outside], tmp_path / "other", None)
    assert entries[0].name == "place"
    assert entries[0].path == outside.resolve().as_posix()


def test_a_tied_report_key_matches_nothing():
    bundle = CoverageBundle(
        lcov={
            "proj/a.c": {1: (1, 1)},
            "other/a.c": {1: (0, 1)},
        }
    )
    assert bundle.percent_for(function(path="a.c", start_line=1, end_line=1)) is None
