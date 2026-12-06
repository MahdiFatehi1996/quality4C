# quality4C

**Quality gates for C code, one metrics snapshot.**

Three tools that share one metrics snapshot: CRAP scores, structural
duplicates, and surviving mutants. They agree on the snapshot layout
[uml-viewer](https://github.com/unclebob/uml-viewer) reads, so one run of each
gives complexity-under-test, duplication, and mutation results on the same
function keys.

[Documentation](https://mahdifatehi1996.github.io/quality4C/)

| Tool | Finds | Writes |
| --- | --- | --- |
| [crap4C](#crap4c) | Function-level CRAP scores: cyclomatic complexity joined with LCOV coverage | `.metrics/crap.edn` |
| [dry4C](#dry4c) | Structurally duplicate functions, by normalized syntax-tree shape | `.metrics/dry.edn` |
| [mutate4C](#mutate4c) | Surviving mutants: one operator or constant changed at a time, tests run against each | `.metrics/mutate/<namespace>.edn` |

## Why quality4C

Complexity alone is misleading: a trivial function no test ever touches
scores better than a tangled one the tests fully cover. CRAP fixes that by
joining cyclomatic complexity with coverage — complexity squared multiplied by
the cube of the uncovered fraction.

Coverage alone is misleading too: it rewards tests that touch code but assert
nothing. Mutation testing changes one operator or constant at a time and runs
your tests against each mutant. A surviving mutant is a change your tests
would not notice.

Duplication by text search misses a renamed copy and flags trivial repeats.
Comparing normalized syntax trees keeps called functions, member names, and
operators, and erases names and literals — a renamed copy still scores `1.0`.

The three tools are entry points of one Python distribution. Each run writes
into the same `.metrics/` snapshot, joined on function name, namespace, and
spans, so the numbers can be read together — and uml-viewer paints them.

## Install

Requires Python 3.11+. Install the distribution, or run a wrapper script and
let the first run build a local `.venv`.

```bash
pip install -e ".[dev]"
```

## Run

From the root of the C project you are analyzing:

```bash
/path/to/quality4C/bin/crap4c src
/path/to/quality4C/bin/dry4c src
/path/to/quality4C/bin/mutate4c src
```

Each tool skips test, generated, and build directories, and prints a report
to stdout. mutate4C joins the CRAP snapshot for function names, namespaces,
and spans, so run crap4C first when you want that alignment.

## crap4C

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

### Run

```bash
bin/crap4c
```

The first run creates `.venv` and installs the tool. From a project root it
walks the tree, skips `test`, `tests`, `spec`, `specs`, `__tests__`, `build`,
`target`, `out`, `dist`, `.git`, `vendor`, `coverage`, and `cmake-build-*`,
and writes two results:

- a table on stdout, worst score first
- `.metrics/crap.edn`, replaced on every successful analysis

```bash
bin/crap4c --no-coverage                  # complexity only; coverage is N/A
bin/crap4c --use-existing-coverage        # read reports already on disk
bin/crap4c src/demo/core.c src/ui         # these files and trees
bin/crap4c --changed                      # git additions and edits
bin/crap4c board                          # path fragment
bin/crap4c --threshold 30                 # exit 2 when the worst score is higher
```

`.c` and `.h` files are analyzed. Files named `test_*.c` or `*_test.c`, and
anything under a test directory, are skipped unless you name the file
explicitly.

### Snapshot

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

### What C counts

Complexity is one plus each `if`, `for`, `while`, `do`, each `case` and
`default` label, `?:`, and `&&` / `||`. `switch`, `else`, and `goto` add
nothing. `static` and `inline` functions are scored like ordinary functions;
prototypes have no body and are ignored.

Functions and complexity are read from the source as written. Macros are not
expanded and `#if` branches are not selected; a function inside an inactive
branch still counts.

### Coverage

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

## dry4C

Structural duplicate finder for C codebases. A C-only adaptation of
[unclebob/dryer](https://github.com/unclebob/dryer).

The tool compares C function definitions by the shape of their normalized
syntax trees. Names, types, field names, and literal values are erased; called
functions, called member names, and operators stay. The score is Jaccard
similarity of structural fingerprints, so a renamed copy scores `1.0` and a
pair whose calls or operators differ scores lower.

### Run

```bash
bin/dry4c
```

The first run creates `.venv` and installs the tool. From a project root it
walks the tree for `.c` and `.h` files, skips test and generated directories,
and writes two results:

- a report on stdout, closest match first
- `.metrics/dry.edn`, replaced on every successful analysis

```bash
bin/dry4c src/demo include         # these files and trees
bin/dry4c --changed                # git additions and edits
bin/dry4c billing                  # path fragment
bin/dry4c --threshold 0.9 src
bin/dry4c --edn --min-lines 3 src
```

```text
--threshold N    Minimum structural similarity score, default 0.82
--min-lines N    Minimum source lines in a candidate function, default 4
--min-nodes N    Minimum normalized syntax nodes, default 20
--format F       text or edn, default text
--edn            Same as --format edn
--text           Same as --format text
```

Text output:

```text
DUPLICATE score=1.00
  src/billing/invoice.c:12-25
  src/billing/receipt.c:30-44
```

EDN output keeps the upstream `{:candidates ...}` shape; no candidates prints
`{:candidates []}`.

```clojure
{:candidates [
 {:score 1.0
  :language "c"
  :left {:file "src/billing/invoice.c", :start-line 12, :end-line 25}
  :right {:file "src/billing/receipt.c", :start-line 30, :end-line 44}
  :left-nodes 88
  :right-nodes 91}
]}
```

### What C compares

A candidate function is a `function_definition` with a body, including
`static` and `inline` definitions in headers. A declaration is not a candidate
function. A duplicate candidate is a pair of candidate functions at or above
the similarity threshold. A function nested inside another function stays part
of the enclosing function, so only the outer function is reported. Macros are
not expanded and `#if` branches are compared as written.

Test files (`*_test.c`, `test_*.c`) and test directories are skipped unless
named explicitly.

### Exit codes

`0` after a report, `1` on a usage error with the usage text on stderr, and
`2` on an unknown `--format`. `--changed` keeps git's own exit code when the
repository cannot be read.

## mutate4C

Mutation testing for C. One run finds the mutation sites in your source,
rewrites one operator or constant at a time, runs your tests against each
mutant, and writes the snapshot [uml-viewer](https://github.com/unclebob/uml-viewer)
already reads.

This is a C-only fork of [unclebob/mutator](https://github.com/unclebob/mutator).
Function names, namespaces, line spans, and byte spans come from crap4C, which
this distribution includes, so `.metrics/mutate` joins `.metrics/crap.edn` on
the same keys.

A mutant is killed when the tests fail or time out. It survives when the
tests still pass. A site on a line the coverage report does not hit is
uncovered and is not run. The score uml-viewer paints is
killed / (killed + survived).

### Run

```bash
bin/mutate4c
```

From a project root the tool walks the tree, skips `test`, `spec`, `build`,
`target`, `coverage`, `CMakeFiles`, and `cmake-build-*`, and writes
`.metrics/mutate/<namespace>.edn`.

The first run of a tree executes every covered mutant. Start with the file
you are working on.

```bash
bin/mutate4c src/demo/core.c          # one file, or a directory
bin/mutate4c --scan src/demo          # list sites, do not run tests
bin/mutate4c --changed                # git additions and edits
bin/mutate4c --mutate-all             # rerun killed mutants too
bin/mutate4c --no-coverage            # do not skip uncovered lines
bin/mutate4c --reuse-coverage         # read reports already on disk
bin/mutate4c --test-command "make check"
bin/mutate4c --lines 12,13 src/demo/core.c
bin/mutate4c --max-workers 3 src/demo/core.c
```

Once a snapshot exists, the next run is differential. It reruns survivors
and every site in a function whose text changed. Killed mutants in an
unchanged function stay killed. `--since-last-run` is that same selection.
`--mutate-all` ignores it.

Exit `0` when every executed mutant was killed. Exit `2` when the baseline
tests fail. Exit `3` when a mutant survives. A failed baseline does not
rewrite the snapshot.

### Workers

Mutants of one file run at the same time. The default is one worker per core.
`--max-workers` sets the cap. The run uses the smaller of that cap, the
number of cores, and the number of selected sites. Files are still taken one
at a time.

Each worker is a directory under `target/mutation-workers`. The file being
mutated is a private copy. The rest of the tree is linked (or copied where a
link is not permitted). The original files stay as they are. The overlay is
removed when that file's mutants finish.

The baseline still runs once, in the real tree, before any worker starts.
The mutant command then runs inside the worker, in the same directory it
would have used in the real tree. A copy left under `target/mutator-backup/`
by an interrupted older run is restored before a non-scan run.

### Snapshot

uml-viewer loads every `*.edn` file under `.metrics/mutate`. Each file is one
namespace. A C namespace is the dotted source path with `src/` and the
extension removed, so `src/demo/board.c` is `demo.board`.

```clojure
{:version 1
 :source "src/demo/board.c"
 :namespace "demo.board"
 :outcomes {"[\"src/demo/board.c\",\"demo.board\",\"defn/place\",10,11,\">\",\">=\"]" :survived}
 :forms [{:id "defn/place"
          :kind "defn"
          :file "src/demo/board.c"
          :line 2
          :end-line 4
          :hash "…"
          :killed 1
          :survived 1
          :uncovered 0
          :sites 2}
         {:id "defn-/hide"
          :kind "defn-"
          :killed 0
          :survived 0
          :uncovered 1
          :sites 1}]}
```

`:sites` is every mutation in the function, including uncovered ones. A
function with internal linkage (`static`) uses `defn-/`, the private form
id uml-viewer understands. The viewer prints `---no mutation sites---` when
that count is zero.

### What C mutates

Tokens inside comments, strings, character literals, and macro bodies are
left alone. A replacement that does not compile fails the test run and counts
as killed.

| Mutation | Examples |
| --- | --- |
| arithmetic | `+`↔`-`, `*`↔`/` |
| comparison | `>`↔`>=`, `<`↔`<=` |
| equality | `==`↔`!=` |
| logical | `&&`↔`||` |
| boolean | `true`↔`false` |
| constant | `0`↔`1` |
| unary | delete `!`, delete unary `-` |

A `*` or `&` that dereferences a pointer or takes an address is a
`pointer_expression`, not a unary operator, so it is never a site. Bitwise
and shift operators are not mutated. `0x0` is not the literal `0` and is not
mutated.

### Tests and coverage

The baseline command has to pass before any mutant runs. A mutant's timeout
is ten times that baseline, and at least two seconds. `--timeout-factor`
changes the multiple. `--test-command` replaces the default.

Default test plan, detected at the project root:

| Project file | Command |
| --- | --- |
| `CMakeLists.txt` | `ctest --output-on-failure` |
| `Makefile` | `make test` |
| none | a command that fails |

Coverage is LCOV from `target/coverage/**/lcov.info` and
`coverage/**/lcov.info`. When the user does not supply `--coverage-command`,
`gcovr --lcov --output target/coverage/c/lcov.info` produces the report at
the project root. `--reuse-coverage` reads what is already on disk. A file
missing from the report is treated as uncovered, and the run says so.

## Development

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/python -m pytest
```

## Hooks

Every `git commit` runs the fast Python gate: `ruff format --check`, `ruff check`, and `mypy` over the Python packages and tests. Wire it up once after cloning:

```bash
bash scripts/install-hooks.sh
```

An unformatted file, a lint violation, or a type error blocks the commit with a message naming the cause; a clean tree commits in seconds.

## Provenance

crap4C adapts [unclebob/crapper](https://github.com/unclebob/crapper); the
CRAP formula and snapshot shape come from [crap4clj](https://github.com/unclebob/crap4clj),
[crap4java](https://github.com/unclebob/crap4java), and
[crap4go](https://github.com/unclebob/crap4go). dry4C derives from
[unclebob/dryer](https://github.com/unclebob/dryer); mutate4C from
[unclebob/mutator](https://github.com/unclebob/mutator). All three are C-only;
C++ is out of scope.

## License

0BSD. See [LICENSE](LICENSE).
