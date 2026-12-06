# C-only scope

The upstream Python tools analyze Clojure, Java, Go, TypeScript, Rust, Python, and Swift. quality4C exists to score C projects, so each fork keeps only the C language module and deletes the others. C++ is out of scope.

crap4C keeps the C language module and drops the rest; dry4C keeps only the C function picker and C node normalization; mutate4C keeps only the C language module. mutate4C takes function names and namespaces from crap4C's C module, so the two snapshots join on the same keys.

**Consequences**: the language registry, discovery extensions, coverage runner, and test fixtures all know one language; every comparison is C-to-C, so no cross-language candidate can appear. Adding another language later means restoring the upstream plugin seam in each tool.
