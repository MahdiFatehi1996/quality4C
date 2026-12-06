# quality4C

Three C quality tools that share one metrics snapshot: crap4C scores CRAP, dry4C finds structural duplicates, and mutate4C measures mutation survival.

## Language

**Suite**:
The three tools shipped together under one version and one release.
_Avoid_: product, bundle, monorepo

**Suite release**:
One release that versions **crap4C**, **dry4C**, and **mutate4C** together.
_Avoid_: per-tool release, package release

**Quality gate**:
The checks that must pass before a change lands: local pre-commit and pre-push hooks in development, and the CI gate on pull requests.
_Avoid_: test suite, hook

**Python gate**:
The **quality gate** applied to quality4C's own Python source: upstream **crapper**, **dryer**, and **mutator** measure it, ruff and mypy cover style and types.
_Avoid_: self-test, dogfooding

**Upstream tools**:
crapper, dryer, and mutator from Uncle Bob's repositories; they compute CRAP, structural duplication, and mutation survival for many languages, including Python, and write the same snapshot layout.
_Avoid_: third-party tools, external tools

**Ratchet**:
A gate that fails when a metric worsens against a committed baseline — for mutation, when survivors exceed the recorded count; the baseline only ever lowers.
_Avoid_: budget, quota

**Docs site**:
The public VitePress site built from `docs/` and the README tool sections, deployed when a **suite release** is published.
_Avoid_: website, wiki

**C function unit**:
A `function_definition` with a body in a `.c` or `.h` file, including `static` and `inline` functions.
_Avoid_: method, procedure, routine

**Decision point**:
A C construct that adds a path through a function: `if`, `for`, `while`, `do`, each `case` or `default` label, `?:`, `&&`, and `||`.
_Avoid_: branch, condition

**Cyclomatic complexity**:
One plus the number of decision points in a C function unit.
_Avoid_: McCabe number

**Coverage**:
The percentage of a function's executable lines that tests hit, read from an LCOV report.
_Avoid_: test percentage, hit rate

**CRAP score**:
`complexity² × (1 − coverage)³ + complexity`; high when a function is both complex and under-tested.
_Avoid_: risk score, quality score

**Namespace**:
The dotted path of a C source file relative to the project root, with `src/` and the extension removed; it distinguishes same-named functions in different files.
_Avoid_: package, module

**Snapshot**:
The `.metrics/*.edn` files the tools write, keyed so uml-viewer can join CRAP, duplication, and mutation results on the same functions.
_Avoid_: report, output

**Normalized form**:
The function's syntax tree with identifiers, field names, type names, and literal values erased; called functions and operators stay.
_Avoid_: canonical form, skeleton

**Fingerprint**:
The serialized normalized form of one syntax node; a function owns the set of fingerprints for its whole subtree.
_Avoid_: hash, signature

**Jaccard similarity**:
Shared fingerprints divided by all fingerprints seen in either function; `1.0` means identical normalized structure.
_Avoid_: overlap score, match percentage

**Duplicate candidate**:
A pair of C function units at or above the similarity threshold.
_Avoid_: clone, match

**Mutation site**:
One operator, boolean, or `0`/`1` constant in the C source that a mutation operator can replace.
_Avoid_: fault, bug

**Mutant**:
The source with exactly one mutation site replaced by its mutant spelling.
_Avoid_: variant, patch

**Killed**:
A mutant whose test run fails or times out.
_Avoid_: caught, detected

**Survived**:
A mutant whose test run still passes; the tests do not distinguish it from the original.
_Avoid_: missed, undetected

**Uncovered**:
A mutation site whose statement anchor line the coverage report does not hit (not merely the site's own line); it is not run.
_Avoid_: skipped, untested

**Test plan**:
The command and working directory used for the baseline and each mutant; the user's `--test-command` overrides project detection.
_Avoid_: test runner, suite

**Mutation snapshot**:
The `.metrics/mutate/<namespace>.edn` file recording killed and survived sites for one C namespace.
_Avoid_: report file, results
