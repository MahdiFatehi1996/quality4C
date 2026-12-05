#!/usr/bin/env python3
"""Aggregate the mutation snapshots and gate the survivor ratchet.

The mutator writes one EDN snapshot per namespace under ``.metrics/mutate``
(``<namespace>.edn``, one directory per namespace segment). Each entry of the
``:outcomes`` map is a mutation site — an EDN string holding a JSON array whose
first element is the source file — paired with a keyword outcome: ``:killed``,
``:survived``, or ``:uncovered``. Only executed sites count; the ratchet fails
when the survivors grow above the committed baseline.

Usage:
    scripts/checks/mutation.py --report-only              # counts only
    scripts/checks/mutation.py --max-survivors 23         # ratchet the survivors

Exit codes: 0 pass, 1 ratchet exceeded, 2 no snapshots or missing baseline.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

# An outcome pair is an EDN string key (a JSON array naming the mutation site)
# followed by a keyword value. Form totals in :forms are integers, so they
# never match; only string -> keyword pairs do.
OUTCOME_RE = re.compile(r'"((?:[^"\\]|\\.)*)"\s+:(\w+)')

EXIT_PASS = 0
EXIT_FAILED = 1
EXIT_BROKEN = 2


def count_outcomes(path: Path) -> tuple[int, int]:
    """Return (killed, survived) for one snapshot; :uncovered sites are skipped."""

    killed = 0
    survived = 0
    text = path.read_text(encoding="utf-8", errors="replace")

    for match in OUTCOME_RE.finditer(text):
        key, outcome = match.groups()
        if not key.startswith("["):
            continue
        if outcome == "killed":
            killed += 1
        elif outcome == "survived":
            survived += 1

    return killed, survived


def aggregate(directory: Path) -> list[tuple[Path, int, int]]:
    """Count (killed, survived) for every snapshot under the directory."""

    return [(snapshot, *count_outcomes(snapshot))
            for snapshot in sorted(directory.rglob("*.edn"))]


def gate(total_survived: int, max_survivors: int | None) -> int:
    """Exit code for the ratchet: 1 above the baseline, 2 without one."""

    if max_survivors is None:
        if total_survived:
            print("mutation: no baseline given; pass --max-survivors with the "
                  "committed value", file=sys.stderr)
            return EXIT_BROKEN
        return EXIT_PASS
    if total_survived > max_survivors:
        print(f"mutation: {total_survived} survivors exceed the ratchet "
              f"of {max_survivors}", file=sys.stderr)
        return EXIT_FAILED
    return EXIT_PASS


def _row(name: str, killed: int, survived: int) -> str:
    executed = killed + survived
    score = 100.0 * killed / executed if executed else 0.0
    return (f"{name:45s} killed={killed:4d} "
            f"survived={survived:3d} score={score:5.1f}%")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--metrics", default=".metrics/mutate",
                        help="snapshot directory, relative to the repo root")
    parser.add_argument("--max-survivors", type=int, default=None,
                        help="fail when the survivors exceed this committed baseline")
    parser.add_argument("--report-only", action="store_true",
                        help="print the counts without gating")
    args = parser.parse_args(argv)

    directory = ROOT / args.metrics
    rows = aggregate(directory)
    if not rows:
        print(f"mutation: no snapshots under {directory}", file=sys.stderr)
        return EXIT_BROKEN

    total_killed = sum(killed for _, killed, _ in rows)
    total_survived = sum(survived for _, _, survived in rows)
    for snapshot, killed, survived in rows:
        print(_row(snapshot.relative_to(directory).as_posix(), killed, survived))
    print(_row("TOTAL", total_killed, total_survived))

    if args.report_only:
        return EXIT_PASS
    return gate(total_survived, args.max_survivors)


if __name__ == "__main__":
    raise SystemExit(main())
