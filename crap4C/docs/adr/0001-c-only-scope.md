# C-only scope

The upstream Python tools analyze Clojure, Java, Go, TypeScript, Rust, and Python. crap4C exists to score C projects, so the fork keeps only the C language module and deletes the others. C++ is out of scope.

Consequences: the language registry, discovery extensions, coverage runner, and test fixtures all know one language; adding another later means restoring the upstream plugin seam.
