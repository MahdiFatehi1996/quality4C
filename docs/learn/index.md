---
title: Learn
description: The concepts behind the quality4C suite, in the order to learn them.
---

# Learn

quality4C answers three questions about a C codebase: which functions are complex and under-tested at the same time, where logic is structurally duplicated, and where the tests are too weak to catch a deliberate fault. One tool answers each question — [`crap4C`](/tools/crap4C), [`dry4C`](/tools/dry4C), and [`mutate4C`](/tools/mutate4C) — and all three write their findings to one snapshot, so the answers join on the same functions.

## The snapshot

Every tool writes its results as EDN under `.metrics/` at the root of the analyzed project: `.metrics/crap.edn`, `.metrics/dry.edn`, and `.metrics/mutate/<namespace>.edn`. The files share one keying scheme, which is what lets [uml-viewer](https://github.com/unclebob/uml-viewer) join CRAP, duplication, and mutation results on the same function.

The key of one function is its **namespace** — the dotted path of its source file relative to the analyzed project, with `src/` and the extension removed — together with the function's own name. Same-named functions in different files therefore stay distinguishable.

## CRAP score

[`crap4C`](/tools/crap4C) measures each C function unit with two numbers: its **cyclomatic complexity** — one plus its decision points (`if`, loops, `case` labels, `?:`, `&&`, `||`) — and its **coverage**, the share of its executable lines the tests hit, read from an LCOV report.

It combines them with the CRAP formula:

```text
CRAP = CC² × (1 − coverage)³ + CC
```

The score is low when a function is either simple or well tested, and explodes when it is both complex and under-tested. As working bands: 1–5 is low, 5–30 is worth a look, and above 30 is complex and under-tested.

::: details Why the cube
The cube on the coverage term is what makes the score punish partial testing: a 50%-covered complexity-5 function is not "half bad", it is well into the warning band. Killing that last uncovered branch drops the term to zero and the score to the bare complexity.
:::

## Duplicate candidates

[`dry4C`](/tools/dry4C) finds pairs of function units with the same structure, not the same text. It first normalizes each function's syntax tree: identifiers, field names, type names, and literal values are erased, while called functions, operators, and tree shape stay. The serialized normalized form of the nodes is the function's **fingerprint** set.

Two functions are a **duplicate candidate** when the **Jaccard similarity** of their fingerprints — shared fingerprints divided by all fingerprints seen in either — crosses the threshold. A candidate means the same shape lives in two places; whether to extract it is a judgement the score only informs.

## Mutants

[`mutate4C`](/tools/mutate4C) asks the harder question: do the tests actually detect faults? A **mutation site** is one operator or constant in the C source that an operator can replace — `<` with `<=`, `0` with `1`, `&&` with `||`. Replacing exactly one site produces a **mutant**, and the tool's test plan runs the suite against each mutant once.

A mutant is **killed** when a test run fails or times out — the tests notice something changed. It has **survived** when the whole suite still passes: the tests do not distinguish the mutant from the original, so that fault-shaped change ships undetected. Sites whose enclosing statement the coverage report never hits are **uncovered** and are not run — a test that does not execute the line cannot kill anything there.

mutate4C joins the CRAP snapshot for function names, namespaces, and spans, so run crap4C first when you want mutation results aligned with CRAP scores.

## Where to go next

Each tool's page under [Tools](/tools/) is the full reference for its CLI — flags, thresholds, and output — generated from the repository README so it cannot drift. The [quick start](/guides/quick-start) runs all three on your project in a handful of commands.
