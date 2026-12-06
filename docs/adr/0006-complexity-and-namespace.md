# Complexity and namespace conventions for C

Complexity mirrors the Java module, the C-like language upstream already scores: `if`, `for`, `while`, `do`, every `case` and `default` label, `?:`, `&&`, and `||` each add one. `switch`, `else`, and `goto` add nothing.

C has no packages, so the namespace is the dotted source path: `src/app/ui/page.c` becomes `app.ui.page`. A static function in another file therefore stays a distinct entry.
