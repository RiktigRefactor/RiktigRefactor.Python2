"""Finds the expression or statements that a range selects.

The 2.7 syntax tree has no end positions, so nothing here computes one.
Instead CPython 2.7 parses the file again with a placeholder in place of the selection:
the selection is the part of the tree that the placeholder replaced, if nothing else in the tree changed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import Position, RefusalError
from riktigrefactor_py2.source_file import TRIVIA, SourceFile
from riktigrefactor_py2.syntax_tree import EXPRESSION_KINDS, Node, is_same_code


@dataclass(frozen=True)
class SelectedExpression:
    file: SourceFile
    start: int
    end: int
    expression: Node


@dataclass(frozen=True)
class SelectedStatements:
    """Whole lines, from the first token of the first statement to the last token of the last one."""

    file: SourceFile
    start: int
    end: int
    statements: list[Node]


class _NothingToReplace(Exception):
    pass


def selection_at(file: SourceFile, start: Position, end: Position, python27: Python27) -> SelectedExpression | SelectedStatements:
    first, last = _token_span(file, file.offset_of(start), file.offset_of(end))
    placeholder = "_riktig_placeholder"
    while placeholder in file.text:
        placeholder += "_"
    texts = [placeholder, _separated(file, first, last, placeholder), f"({placeholder})"]
    as_statement, *as_expression = python27.reports_on([file.with_replacement(first, last, text) for text in texts])
    if _fills_its_lines(file, first, last):
        statements = _part_replaced_by(placeholder, as_statement, file)
        if isinstance(statements, list):
            return SelectedStatements(file, first, last, statements)
    # Parentheses that belong to a call, as in `f(x)`, cannot be left out; a decorator cannot be in parentheses.
    parts = [_expression_replaced_by(placeholder, report, file) for report in as_expression]
    if parts[0] is not None and parts[0] is parts[1]:
        return SelectedExpression(file, first, last, parts[0])
    raise RefusalError(
        "invalid-selection",
        "The selection must be exactly one expression, or whole statements of one block that fill their lines.",
        file.position_of(first),
    )


def _separated(file: SourceFile, start: int, end: int, placeholder: str) -> str:
    before = "" if file.text[start - 1 : start].isspace() else " "
    after = "" if file.text[end : end + 1].isspace() else " "
    return f"{before}{placeholder}{after}"


def _part_replaced_by(placeholder: str, report: dict[str, Any], file: SourceFile) -> Node | list[Node] | None:
    if "error" in report:
        return None
    try:
        return _replaced_part(file.tree, Node(report["tree"]), placeholder)
    except _NothingToReplace:
        return None


def _expression_replaced_by(placeholder: str, report: dict[str, Any], file: SourceFile) -> Node | None:
    part = _part_replaced_by(placeholder, report, file)
    if isinstance(part, list):
        is_expression = len(part) == 1 and part[0].kind == "Expr"
        return part[0]["value"] if is_expression else None
    return part


def _token_span(file: SourceFile, start: int, end: int) -> tuple[int, int]:
    """The selection without the spaces and comments around it."""
    tokens = [token for token in file.tokens if token.kind not in TRIVIA and token.start < end and token.end > start]
    if not tokens or tokens[0].start < start or tokens[-1].end > end:
        raise RefusalError(
            "invalid-selection", "The selection is empty or starts or ends inside a word.", file.position_of(start)
        )
    return tokens[0].start, tokens[-1].end


def _fills_its_lines(file: SourceFile, start: int, end: int) -> bool:
    first_line, last_line = file.line_of(start), file.line_of(end)
    before = file.text[file.line_starts[first_line - 1] : start]
    line_end = file.line_starts[last_line - 1] + len(file.line_text(last_line))
    after = file.text[end:line_end].strip()
    continues_line_before = first_line > 1 and file.line_text(first_line - 1).rstrip().endswith("\\")
    return not before.strip() and (not after or after.startswith("#")) and not continues_line_before


def _is_placeholder(node: Any, placeholder: str) -> bool:
    return isinstance(node, Node) and node.kind == "Name" and node["id"] == placeholder


def _replaced_part(original: Node, replaced: Node, placeholder: str) -> Node | list[Node]:
    """The expression, or the list of statements, of `original` that is the placeholder in `replaced`."""
    for field in original.fields.keys() | replaced.fields.keys():
        old, new = original.fields.get(field), replaced.fields.get(field)
        if is_same_code(old, new):
            continue
        if any(not is_same_code(original[other], replaced.fields.get(other)) for other in original.fields.keys() - {field}):
            raise _NothingToReplace
        if isinstance(old, list) and isinstance(new, list):
            return _replaced_part_of_list(old, new, placeholder)
        return _replaced_node(old, new, placeholder)
    raise _NothingToReplace


def _replaced_node(old: Any, new: Any, placeholder: str) -> Node | list[Node]:
    if _is_placeholder(new, placeholder) and isinstance(old, Node) and old.kind in EXPRESSION_KINDS:
        if new["ctx"] != "Load":
            raise RefusalError("expression-is-assignment-target", "The selected expression is assigned to or deleted.")
        return old
    if isinstance(old, Node) and isinstance(new, Node) and old.kind == new.kind:
        return _replaced_part(old, new, placeholder)
    raise _NothingToReplace


def _replaced_part_of_list(old: list[Any], new: list[Any], placeholder: str) -> Node | list[Node]:
    for index, item in enumerate(new):
        if isinstance(item, Node) and item.kind == "Expr" and _is_placeholder(item["value"], placeholder):
            after = len(new) - index - 1
            end = len(old) - after
            if end > index and is_same_code(old[:index], new[:index]) and is_same_code(old[end:], new[index + 1 :]):
                return old[index:end]
            raise _NothingToReplace
    different = [index for index, (one, other) in enumerate(zip(old, new, strict=False)) if not is_same_code(one, other)]
    if len(old) != len(new) or len(different) != 1:
        raise _NothingToReplace
    return _replaced_node(old[different[0]], new[different[0]], placeholder)
