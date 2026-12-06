---
title: Quick start
description: From installing quality4C to three quality reports on your C project.
---

# Quick start

The end result: three reports on a C project — CRAP scores, duplicate candidates, and surviving mutants — printed to stdout and written under `.metrics/` for [uml-viewer](https://github.com/unclebob/uml-viewer) to read together.

## Install

Requires Python 3.11+. From a checkout of quality4C:

```bash
pip install -e .
```

## Run the tools

From the root of the C project you are analyzing:

```bash
/path/to/quality4C/bin/crap4c src
/path/to/quality4C/bin/dry4c src
/path/to/quality4C/bin/mutate4c src
```

Each tool skips test, generated, and build directories, prints a report to stdout, and writes its snapshot under `.metrics/`. The first `bin/` run builds a local `.venv` for itself.

## Read the results together

Run crap4C before mutate4C when you want mutation results joined with CRAP: mutate4C reuses the CRAP snapshot for function names, namespaces, and spans. Point [uml-viewer](https://github.com/unclebob/uml-viewer) at the analyzed project to see all three overlaid on one view.

## What the numbers mean

The [Learn section](/learn/) teaches the concepts behind the reports — the snapshot, the CRAP score, duplicate candidates, and mutants — in the order to learn them. Each tool's page under [Tools](/tools/) is the full reference for its CLI.
