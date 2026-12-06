---
layout: home
description: quality4C is C code quality tools that share one metrics snapshot.
hero:
  name: quality4C
  text: C code quality tools, one metrics snapshot
  tagline: CRAP scores, structural duplication, and mutation testing for C projects — written to the snapshot layout [uml-viewer](https://github.com/unclebob/uml-viewer) reads.
  actions:
    - theme: brand
      text: Quick start
      link: /guides/quick-start
    - theme: alt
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

Install and run all three on your project with the [quick start](/guides/quick-start);
[Learn](/learn/) teaches the concepts behind the reports in the order to learn them.

Built from <SiteVersion />.

</main>
