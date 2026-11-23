"""C functions and cyclomatic complexity.

Every `function_definition` with a body is scored, including `static` and
`inline` functions in headers. Prototypes have no body and are ignored.
Decision points are `if`, `for`, `while`, `do`, each `case` and `default`
label, `?:`, and `&&` / `||`; `switch`, `else`, and `goto` add nothing.
The namespace is the dotted source path with `src/` and the extension removed,
so a static function in another file stays a distinct entry.
"""

from crap4c.languages.treesitter import (
    binary_logic,
    complexity,
    descendants,
    end_line,
    node_text,
    parse,
    start_line,
)
from crap4c.model import Function

_DECISIONS = {
    "if_statement",
    "for_statement",
    "while_statement",
    "do_statement",
    "case_statement",
    "conditional_expression",
}
_C_SUFFIXES = (".c", ".h")


def _is_decision(node) -> bool:
    return node.type in _DECISIONS or binary_logic(node)


def _skip(_node) -> bool:
    return False


def _strip_root_prefix(relative: str, project_root: str | None) -> str:
    root = (project_root or "").replace("\\", "/").rstrip("/")
    if root and root != "." and relative.startswith(root + "/"):
        return relative[len(root) + 1 :]
    if relative.startswith("./"):
        return relative[2:]
    return relative


def _strip_src_dir(relative: str) -> str:
    if relative.startswith("src/"):
        return relative[4:]
    return relative


def _strip_suffix(relative: str) -> str:
    for suffix in _C_SUFFIXES:
        if relative.endswith(suffix):
            return relative[: -len(suffix)]
    return relative


def source_namespace(path: str, project_root: str | None = None) -> str:
    """Dotted source path: `src/app/ui/page.c` becomes `app.ui.page`."""

    relative = _strip_root_prefix(path.replace("\\", "/"), project_root)
    relative = _strip_src_dir(relative)
    return _strip_suffix(relative).replace("/", ".")


def _function_declarator(node):
    current = node
    while current is not None:
        if current.type == "function_declarator":
            return current
        current = current.child_by_field_name("declarator")
    return None


def _name_node(node):
    """Identifier the function declares, through pointer and paren declarators.

    `int *find(void)` nests a `function_declarator` inside a
    `pointer_declarator`. `int (*handler(int))(int)` nests another
    `function_declarator` for the return type; the first identifier in the
    declarator field is still the function name.
    """

    declarator = _function_declarator(node.child_by_field_name("declarator"))
    if declarator is None:
        return None
    core = declarator.child_by_field_name("declarator")
    if core is None:
        return None
    for item in descendants(core):
        if item.type == "identifier":
            return item
    return None


def functions_in_source(
    source: str, path: str, project_root: str | None = None
) -> list[Function]:
    data, tree = parse(source, "c")
    namespace = source_namespace(path, project_root)
    found: list[Function] = []
    for node in descendants(tree.root_node):
        if node.type != "function_definition":
            continue
        if node.child_by_field_name("body") is None:
            continue
        name_node = _name_node(node)
        if name_node is None:
            continue
        found.append(
            Function(
                name=node_text(data, name_node),
                namespace=namespace,
                complexity=complexity(node, _is_decision, _skip),
                start_line=start_line(node),
                end_line=end_line(node),
                path=path,
                language="c",
                start_byte=node.start_byte,
                end_byte=node.end_byte,
            )
        )
    return found
