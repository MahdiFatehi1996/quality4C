# Analyze C source text without preprocessing

Functions and complexity are read from the source as written, using the tree-sitter C grammar. Macros are not expanded and `#if` branches are not selected; a function inside an inactive branch still counts.

Preprocessing would require a toolchain command, include paths, and per-project configuration, and it would make line numbers drift from the file a developer edits. The cost is that macro-generated functions are invisible and conditional compilation is not resolved.
