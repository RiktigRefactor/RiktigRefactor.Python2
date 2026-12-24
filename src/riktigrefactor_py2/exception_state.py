"""In Python 2, `sys.exc_info()` and a bare `raise` see a handled exception until the function that handled it returns."""

from __future__ import annotations

import ast
from collections.abc import Iterable

from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.syntax_tree import FUNCTION_SCOPES, Node, scope_of
from riktigrefactor_py2.unsafe_code import ProgramAccess
from riktigrefactor_py2.variables import is_in_loop

HANDLES_EXCEPTIONS = {"TryExcept", "With"}
READS_THE_EXCEPTION = {
    "exc_info", "exc_clear", "exc_type", "exc_value", "exc_traceback", "format_exc", "print_exc", "exception",
}  # fmt: skip


def refuse_visible_exception_state(program: ProgramAccess, statements: list[Node], function: Node) -> None:
    """Follows calls by name from the code of the function that can run after the selection."""
    handling = [node for statement in statements for node in statement.walk() if node.kind in HANDLES_EXCEPTIONS]
    if not handling:
        return
    is_repeated = is_in_loop(statements[0], function)
    selected = {node for statement in statements for node in statement.walk()}
    later = [
        node
        for node in function.walk()
        if node not in selected
        and (is_repeated or scope_of(node) is not function or not _is_on_a_line_before(node, statements[0]))
    ]
    calls = [node for node in later if node.kind in {"Name", "Attribute"} and not _has_its_own_exception(node, statements)]
    reached = program.reached_code.reached_from(calls)
    if _reads_an_older_exception(later, statements) or any(
        _reads_an_older_exception(code.walk(), statements) for code in reached
    ):
        raise RefusalError(
            "exception-state-visible",
            "Code after the selection reads the current exception, and could see one that the selection handled.",
            program.file.start_of(handling[0]),
            "Select up to the end of the function.",
        )


def _is_on_a_line_before(node: Node, statement: Node) -> bool:
    return (node.with_position().line or 0) < statement.line


def _reads_an_older_exception(nodes: Iterable[Node], selected: list[Node]) -> bool:
    return any(_reads_the_exception(node) and not _has_its_own_exception(node, selected) for node in nodes)


def _reads_the_exception(node: Node) -> bool:
    if node.kind == "Raise":
        return node["type"] is None
    if node.kind == "keyword":
        return ast.literal_eval(node["arg"]) == "exc_info"
    if node.kind == "Name":
        return node["id"] in READS_THE_EXCEPTION
    return node.kind == "Attribute" and node["attr"] in READS_THE_EXCEPTION


def _has_its_own_exception(node: Node, selected: list[Node]) -> bool:
    """Whether an `except` clause that does not hold the selection catches an exception just before the node runs."""
    child = node
    for ancestor in node.ancestors():
        if ancestor.kind in FUNCTION_SCOPES:
            return False
        if ancestor.kind == "ExceptHandler" and any(child is statement for statement in ancestor["body"]):
            return not selected[0].is_inside([ancestor])
        child = ancestor
    return False
