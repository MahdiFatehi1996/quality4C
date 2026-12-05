# quality4C

C code quality tools that share one metrics snapshot.

| Tool | Finds | Writes |
| --- | --- | --- |
| [crap4C](./crap4C) | Function-level CRAP scores: cyclomatic complexity joined with LCOV coverage | `.metrics/crap.edn` |
| [dry4C](./dry4C) | Structurally duplicate functions, by normalized syntax-tree shape | `.metrics/dry.edn` |
| [mutate4C](./mutate4C) | Surviving mutants: one operator or constant changed at a time, tests run against each | `.metrics/mutate/<namespace>.edn` |

The tools are independent Python packages, each with its own README, ADRs, and tests. They agree on the snapshot layout [uml-viewer](https://github.com/unclebob/uml-viewer) reads, so one run of each gives CRAP, duplication, and mutation results on the same function keys.

## Install

Requires Python 3.11+. Install a tool, or run its wrapper script and let the first run build a local `.venv`.

```bash
cd crap4C && pip install -e ".[dev]"
cd dry4C && pip install -e ".[dev]"
cd mutate4C && pip install -e ".[dev]"
```

## Run

From the root of the C project you are analyzing:

```bash
/path/to/quality4C/crap4C/crap4c src
/path/to/quality4C/dry4C/dry4c src
/path/to/quality4C/mutate4C/mutate4c src
```

Each tool skips test, generated, and build directories, and prints a report to stdout. mutate4C joins the CRAP snapshot for function names, namespaces, and spans, so run crap4C first when you want that alignment.

## Hooks

Every `git commit` runs the fast Python gate: `ruff format --check`, `ruff check`, and `mypy` over the Python packages and tests. Wire it up once after cloning:

```bash
pip install -e ".[dev]"
bash scripts/install-hooks.sh
```

An unformatted file, a lint violation, or a type error blocks the commit with a message naming the cause; a clean tree commits in seconds.

## Layout

```text
crap4C/     CRAP metrics
dry4C/      structural duplication
mutate4C/   mutation testing
```

## License

0BSD. See [LICENSE](LICENSE).
