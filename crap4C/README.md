# crap4C

CRAP scores for C projects. One run finds every C function unit, computes its
cyclomatic complexity, joins it with LCOV coverage, and writes the snapshot
[uml-viewer](https://github.com/unclebob/uml-viewer) already reads.

The formula is the one from [crap4clj](https://github.com/unclebob/crap4clj),
[crap4java](https://github.com/unclebob/crap4java), and
[crap4go](https://github.com/unclebob/crap4go):

```text
CRAP = CC² × (1 − coverage)³ + CC
```

`CC` is cyclomatic complexity. `coverage` is the fraction of the function
exercised by tests. A score of 1–5 is low risk, 5–30 is worth a look, and 30+
is complex and under-tested.

A C-only adaptation of [unclebob/crapper](https://github.com/unclebob/crapper).
C++ is out of scope.

## Run

```bash
./crap4c
```

The first run creates `.venv` and installs the tool. From a project root it
walks the tree, skips `test`, `tests`, `spec`, `specs`, `__tests__`, `build`,
`target`, `out`, `dist`, `.git`, `vendor`, `coverage`, and `cmake-build-*`,
and writes two results:

- a table on stdout, worst score first
- `.metrics/crap.edn`, replaced on every successful analysis

```bash
./crap4c --no-coverage                  # complexity only; coverage is N/A
./crap4c --use-existing-coverage        # read reports already on disk
./crap4c src/demo/core.c src/ui         # these files and trees
./crap4c --changed                      # git additions and edits
./crap4c board                          # path fragment
./crap4c --threshold 30                 # exit 2 when the worst score is higher
```

`.c` and `.h` files are analyzed. Files named `test_*.c` or `*_test.c`, and
anything under a test directory, are skipped unless you name the file
explicitly.

## Snapshot

`.metrics/crap.edn` has the same shape crap4clj writes:

```clojure
{:entries [{:name "place"
            :namespace "app.board"
            :complexity 3
            :coverage 75.0
            :crap 3.1}]}
```

uml-viewer groups entries by `:namespace` and joins each operation on `:name`.
`nil` coverage is what `--no-coverage` writes: complexity only, and CRAP is
`nil` too. A function the coverage report does not mention scores 0%.

The namespace is the dotted source path with `src/` and the extension removed:
`src/app/board.c` becomes `app.board`. A static function in another file
therefore stays a distinct entry. The name is the declared function identifier.

## What C counts

Complexity is one plus each `if`, `for`, `while`, `do`, each `case` and
`default` label, `?:`, and `&&` / `||`. `switch`, `else`, and `goto` add
nothing. `static` and `inline` functions are scored like ordinary functions;
prototypes have no body and are ignored.

Functions and complexity are read from the source as written. Macros are not
expanded and `#if` branches are not selected; a function inside an inactive
branch still counts.

## Coverage

By default a run deletes the previous C report and regenerates it:

| Language | Command | Report |
| --- | --- | --- |
| C | `gcovr --lcov --output target/coverage/c/lcov.info` | `target/coverage/**/lcov.info` |

LCOV is merged from `target/coverage/**/lcov.info` and
`coverage/**/lcov.info`. If `gcovr` is not installed, the run warns
`gcovr is not installed. C coverage will score 0%.` and continues. A missing
report scores every function 0%. Pass `--coverage-command` to replace gcovr
with one command of your own; a non-zero status means stale reports on disk
are not reused. `--no-coverage` is the run that leaves coverage and CRAP as
N/A.

## Development

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
PYTHONPATH=src .venv/bin/python -m pytest
```

## License

0BSD. See [LICENSE](LICENSE). The CRAP formula, architecture, and report
format come from [unclebob/crapper](https://github.com/unclebob/crapper).
