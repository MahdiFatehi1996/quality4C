# crap4C

CRAP scoring for C projects: it finds C functions, measures their complexity and test coverage, and ranks the riskiest first.

## Language

**C function unit**:
A `function_definition` with a body in a `.c` or `.h` file, including `static` and `inline` functions.
_Avoid_: method, procedure, routine

**Decision point**:
A C construct that adds a path through a function: `if`, `for`, `while`, `do`, each `case` or `default` label, `?:`, `&&`, and `||`.
_Avoid_: branch, condition

**Cyclomatic complexity**:
One plus the number of decision points in a C function unit.
_Avoid_: CC, McCabe number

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
The `.metrics/crap.edn` file holding one entry per function in the shape uml-viewer reads.
_Avoid_: report file, metrics file
