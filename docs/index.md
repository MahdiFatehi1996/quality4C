---
layout: home
description: quality4C is C code quality tools that share one metrics snapshot.
hero:
  name: quality4C
  text: C code quality tools, one metrics snapshot
  tagline: CRAP scores, structural duplication, and mutation testing for C projects — written to the snapshot layout [uml-viewer](https://github.com/unclebob/uml-viewer) reads.
  actions:
    - theme: brand
      text: Browse the tools
      link: /tools/
    - theme: alt
      text: View on GitHub
      link: https://github.com/MahdiFatehi1996/quality4C
features:
  - title: crap4C
    details: Function-level CRAP scores — cyclomatic complexity joined with LCOV coverage — written to .metrics/crap.edn.
    link: /tools/crap4C
  - title: dry4C
    details: Structurally duplicate functions, found by normalized syntax-tree shape, written to .metrics/dry.edn.
    link: /tools/dry4C
  - title: mutate4C
    details: Surviving mutants — one operator or constant changed at a time — joined with the CRAP snapshot.
    link: /tools/mutate4C
---

<main id="main-content">

## The suite

The three tools are entry points of one Python distribution. They agree on the
snapshot layout [uml-viewer](https://github.com/unclebob/uml-viewer) reads, so
one run of each gives CRAP, duplication, and mutation results on the same
function keys.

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

Each tool skips test, generated, and build directories, and prints a report to
stdout. mutate4C joins the CRAP snapshot for function names, namespaces, and
spans, so run crap4C first when you want that alignment. The per-tool pages
cover the full CLI.

Built from <SiteVersion />.

</main>
