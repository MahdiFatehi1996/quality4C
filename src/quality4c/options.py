"""The table-driven command-line parser shared by the crap4c, dry4c and
mutate4c CLIs.

Each CLI declares its `Spec`: the default action, its help text, the
value-taking options with their setters, the no-value flags, and the
post-parse usage checks. This module runs the loop and builds the usage
results, so the packages share one parser instead of three clones — the
dry4C duplication gate (below 0.8) holds them to it.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any


def take(args: list[str], index: int, option: str) -> str:
    """The value after the option at `index`, or ValueError naming it."""
    if index + 1 >= len(args) or not args[index + 1] or args[index + 1].startswith("-"):
        raise ValueError(f"{option} requires a value")
    return args[index + 1]


@dataclass(frozen=True)
class Spec:
    """One CLI's parsing declaration for `parse_arguments`.

    `options` is the package's `Options` class; `valued` maps an option to a
    setter called with the value that follows it; `flags` maps an option to
    the attribute name and value to set; `check` runs the post-parse usage
    checks and returns the error `Options`, or None.
    """

    options: Callable[..., Any]
    action: str
    help_text: str
    valued: Mapping[str, Callable[[Any, str], None]]
    flags: Mapping[str, tuple[str, Any]]
    check: Callable[[Any], Any | None]


def _apply_arg(options: Any, args: list[str], index: int, spec: Spec) -> int:
    arg = args[index]
    if arg in spec.valued:
        spec.valued[arg](options, take(args, index, arg))
        return index + 2
    if arg in spec.flags:
        name, value = spec.flags[arg]
        setattr(options, name, value)
        return index + 1
    if arg.startswith("-"):
        raise ValueError(f"Unknown option: {arg}")
    options.positionals.append(arg)
    return index + 1


def _parse_options(options: Any, args: list[str], spec: Spec) -> Any:
    index = 0
    while index < len(args):
        index = _apply_arg(options, args, index, spec)
    return options


def parse_arguments(spec: Spec, argv: list[str] | None = None) -> Any:
    args = list(sys.argv[1:] if argv is None else argv)
    if any(arg in {"-h", "--help"} for arg in args):
        return spec.options(action="help", message=spec.help_text, exit_code=0)
    try:
        options = _parse_options(spec.options(action=spec.action), args, spec)
    except ValueError as exc:
        return spec.options(action="help", message=f"{exc}\n\n{spec.help_text}", exit_code=1)
    conflict = spec.check(options)
    if conflict is not None:
        return conflict
    return options
