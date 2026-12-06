"""C function extraction."""

from crap4c.languages.c import functions_in_source as c_functions
from crap4c.model import Function

_READERS = {
    "c": c_functions,
}


def functions_in_file(
    language: str, source: str, path: str, project_root: str
) -> list[Function]:
    reader = _READERS.get(language)
    if reader is None:
        return []
    return reader(source, path, project_root)
