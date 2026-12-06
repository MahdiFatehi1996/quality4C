"""Tests for the mutation survivor ratchet (scripts/checks/mutation.py).

The script stays outside the shipped distribution, so the test imports it by
path. Fixtures are snapshots exactly as the mutator writes them: one EDN map
per namespace under `.metrics/mutate/<namespace>.edn`, whose `:outcomes` map
pairs a mutation site (a JSON array) with a `:killed`/`:survived`/`:uncovered`
keyword.
"""

import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "checks" / "mutation.py"

_spec = importlib.util.spec_from_file_location("mutation_gate", SCRIPT)
assert _spec is not None and _spec.loader is not None
mutation = importlib.util.module_from_spec(_spec)
sys.modules["mutation_gate"] = mutation
_spec.loader.exec_module(mutation)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "mutate"
# engine.edn: 3 killed, 2 survived, 1 uncovered; report.edn: 4 killed, 1 survived.
TOTAL_KILLED = 7
TOTAL_SURVIVED = 3


def run(argv, capsys):
    code = mutation.main(argv)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_aggregates_killed_and_survived_across_namespace_snapshots():
    rows = mutation.aggregate(FIXTURES)

    assert [path.name for path, _, _ in rows] == ["engine.edn", "report.edn"]
    assert sum(killed for _, killed, _ in rows) == TOTAL_KILLED
    assert sum(survived for _, _, survived in rows) == TOTAL_SURVIVED


def test_form_totals_do_not_inflate_outcome_counts():
    # Each fixture also carries per-form killed/survived integer totals in its
    # :forms vector; only the :outcomes pairs count.
    engine = next(
        survived for path, _, survived in mutation.aggregate(FIXTURES) if path.name == "engine.edn"
    )
    assert engine == 2


def test_gate_fails_when_survivors_exceed_the_baseline(capsys):
    code, out, err = run(["--metrics", str(FIXTURES), "--max-survivors", "2"], capsys)

    assert code != 0
    assert "3" in err and "2" in err
    assert "TOTAL" in out


def test_gate_passes_when_survivors_are_at_or_below_the_baseline(capsys):
    at = run(["--metrics", str(FIXTURES), "--max-survivors", str(TOTAL_SURVIVED)], capsys)
    below = run(["--metrics", str(FIXTURES), "--max-survivors", str(TOTAL_SURVIVED + 1)], capsys)

    assert at[0] == 0
    assert below[0] == 0


def test_missing_baseline_fails_when_survivors_are_present(capsys):
    code, out, err = run(["--metrics", str(FIXTURES)], capsys)

    assert code != 0
    assert "baseline" in err or "--max-survivors" in err
    assert str(TOTAL_SURVIVED) in out


def test_missing_baseline_passes_when_nothing_survived(capsys, tmp_path):
    snapshot = tmp_path / "clean.edn"
    snapshot.write_text(
        '{:version 1 :tested-at "2026-12-05T08:00:00+01:00" :source "src/x.py" '
        ':namespace "x" :outcomes {"[\\"src/x.py\\",\\"x\\",\\"f/g\\",1,3,\\"a\\",\\"b\\"]" '
        ":killed} :forms []}\n",
        encoding="utf-8",
    )

    code, _, err = run(["--metrics", str(tmp_path)], capsys)

    assert code == 0
    assert err == ""


def test_report_only_prints_counts_without_gating(capsys):
    code, out, err = run(["--metrics", str(FIXTURES), "--report-only"], capsys)

    assert code == 0
    assert err == ""
    assert f"survived={TOTAL_SURVIVED:3d}" in out
    assert "killed=" in out
    assert "engine.edn" in out and "report.edn" in out


def test_no_snapshots_fails_even_in_report_only_mode(capsys, tmp_path):
    code, out, err = run(["--metrics", str(tmp_path), "--report-only"], capsys)

    assert code != 0
    assert "no snapshots" in err
    assert out == ""


def test_baseline_file_is_read_correctly(capsys, tmp_path):
    # scripts/checks/mutation-baseline.txt shape: '#'-comment lines plus one
    # line holding just the committed survivor count.
    baseline = tmp_path / "mutation-baseline.txt"
    baseline.write_text(
        f"# Committed nightly ratchet. Only ever lowered by a maintainer.\n{TOTAL_SURVIVED}\n",
        encoding="utf-8",
    )

    argv = ["--metrics", str(FIXTURES), "--baseline-file", str(baseline)]
    at = run(argv, capsys)
    baseline.write_text("2\n", encoding="utf-8")
    above = run(argv, capsys)

    assert at[0] == 0
    assert above[0] != 0
    assert "exceed the ratchet of 2" in above[2]


def test_missing_baseline_file_fails_with_a_clear_message(capsys, tmp_path):
    code, _, err = run(
        ["--metrics", str(FIXTURES), "--baseline-file", str(tmp_path / "absent.txt")],
        capsys,
    )

    assert code == mutation.EXIT_BROKEN
    assert "absent.txt" in err and "baseline" in err


def test_baseline_file_without_a_count_fails_with_a_clear_message(capsys, tmp_path):
    # The header-only file the repo commits before the first measurement.
    baseline = tmp_path / "mutation-baseline.txt"
    baseline.write_text(
        "# The first nightly run with measure_only fills in the count.\n\n",
        encoding="utf-8",
    )

    code, _, err = run(["--metrics", str(FIXTURES), "--baseline-file", str(baseline)], capsys)

    assert code == mutation.EXIT_BROKEN
    assert "mutation-baseline.txt" in err and "baseline" in err


def test_baseline_file_rejects_a_malformed_count(capsys, tmp_path):
    baseline = tmp_path / "mutation-baseline.txt"
    baseline.write_text("not a number\n", encoding="utf-8")

    code, _, err = run(["--metrics", str(FIXTURES), "--baseline-file", str(baseline)], capsys)

    assert code == mutation.EXIT_BROKEN
    assert "mutation-baseline.txt" in err and "baseline" in err


def test_baseline_file_and_max_survivors_conflict(capsys, tmp_path):
    baseline = tmp_path / "mutation-baseline.txt"
    baseline.write_text(f"{TOTAL_SURVIVED}\n", encoding="utf-8")

    code, _, err = run(
        ["--metrics", str(FIXTURES), "--baseline-file", str(baseline), "--max-survivors", "1"],
        capsys,
    )

    assert code == mutation.EXIT_BROKEN
    assert "--max-survivors" in err and "--baseline-file" in err
