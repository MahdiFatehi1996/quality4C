# Analyze C source text without preprocessing

Functions, complexity, and duplicates are read from the source as written, using the tree-sitter C grammar. Macros are not expanded and `#if` branches are not selected; a function inside an inactive branch still counts, and duplicate comparison sees the branches as written.

Preprocessing would require a toolchain command, include paths, and per-project configuration, and it would make line numbers drift from the file a developer edits. The cost is that macro-generated functions are invisible, conditional compilation is not resolved, and two files that compile to the same code through different macros are not reported as duplicates.
