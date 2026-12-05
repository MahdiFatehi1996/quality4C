"""Shared tree-sitter helpers for C."""

from functools import lru_cache


@lru_cache(maxsize=None)
def parser_for(language: str):
    from tree_sitter_language_pack import download, get_parser

    download([language])
    return get_parser(language)


def parse(source: str, language: str):
    data = source.encode("utf-8")
    tree = parser_for(language).parse(data)
    return data, tree


def node_text(data: bytes, node) -> str:
    return data[node.start_byte : node.end_byte].decode("utf-8")


def start_line(node) -> int:
    return node.start_point[0] + 1


def end_line(node) -> int:
    row, col = node.end_point
    if col == 0:
        return max(start_line(node), row)
    return row + 1


def descendants(node):
    stack = [node]
    while stack:
        current = stack.pop()
        yield current
        stack.extend(reversed(current.children))


def complexity(node, is_decision, skip) -> int:
    """McCabe complexity of `node`: 1 plus each decision in the subtree.

    The walk is a stack, not recursion. A generated expression can be deeper
    than Python's call limit.
    """

    score = 1
    stack = [node]
    while stack:
        current = stack.pop()
        if skip(current):
            continue
        if is_decision(current):
            score += 1
        stack.extend(reversed(current.children))
    return score


def binary_logic(node) -> bool:
    return node.type == "binary_expression" and any(
        child.type in {"&&", "||"} for child in node.children
    )
