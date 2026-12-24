"""Extract Variable: docs/extract-variable.md says what it does and why that preserves behavior."""

from __future__ import annotations

import re

from riktigrefactor_py2.dynamic_access import ImportedNames
from riktigrefactor_py2.evaluation_order import evaluated_before
from riktigrefactor_py2.exception_information import is_traceback_item
from riktigrefactor_py2.extract_iife import function_around, is_in_parentheses
from riktigrefactor_py2.function_body_syntax import refuse_changed_truth_tests, refuse_part_of_constant, refuse_unsupported_syntax
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.new_name import is_identifier
from riktigrefactor_py2.protocol import Position, RefusalError, TextEdit
from riktigrefactor_py2.selection import SelectedExpression, selection_at
from riktigrefactor_py2.source_file import TRIVIA, SourceFile, Token
from riktigrefactor_py2.stability import Stability
from riktigrefactor_py2.syntax_tree import Node
from riktigrefactor_py2.unsafe_code import (
    ProgramAccess,
    refuse_builtins_as_values,
    refuse_code_that_lists,
    refuse_frames_reached_from_function_around,
    refuse_mixed_indentation,
    refuse_names_added_at_run_time,
)
from riktigrefactor_py2.variables import Variables
from riktigrefactor_py2.verification import verify_variable
from riktigrefactor_py2.workspace import Workspace


def extract_variable(
    file: SourceFile, start: Position, end: Position, new_name: str, workspace: Workspace, python27: Python27
) -> list[TextEdit]:
    selection = selection_at(file, start, end, python27)
    if not isinstance(selection, SelectedExpression):
        raise RefusalError("invalid-selection", "The selection must be an expression inside a statement.", start)
    expression = selection.expression
    variables = Variables(file.tree)
    function = function_around(file, expression)
    program = ProgramAccess(file, workspace, python27)
    refuse_mixed_indentation(file)
    refuse_builtins_as_values(program)
    refuse_names_added_at_run_time(file, expression)
    refuse_code_that_lists(file, function)
    refuse_frames_reached_from_function_around(program, expression)
    _refuse_traceback(file, expression)
    refuse_unsupported_syntax(file, [expression])
    refuse_changed_truth_tests(file, expression)
    refuse_part_of_constant(file, expression)
    statement, earlier = evaluated_before(file, expression)
    if statement.kind == "Expr" and statement["value"] is expression:
        raise RefusalError("statement-not-supported", "The selection is a whole statement; its value is not used.", start)
    _refuse_unusable_name(file, new_name, function)

    stability = Stability(file, variables, statement, [*earlier, expression], program)
    if not stability.is_stable(expression):
        for node in earlier:
            if not stability.is_stable(node):
                raise RefusalError(
                    "evaluation-order-changes",
                    "The statement evaluates this before the selection. The new variable would swap them, and that may show.",
                    file.start_of(node),
                    "Select an expression that includes it, or one that is evaluated first.",
                )

    edits = [_new_assignment(selection, statement, new_name), _use_of_variable(selection, new_name)]
    verify_variable(file, statement, expression, file.with_edits(edits), new_name, python27)
    return edits


def _refuse_traceback(file: SourceFile, expression: Node) -> None:
    value = expression["value"] if is_traceback_item(expression) else expression
    if value.kind == "Call" and ImportedNames(file.tree).path_of(value["func"]) == "sys.exc_info":
        raise RefusalError(
            "frame-inspection",
            "The new variable would have a traceback, which would keep the variables of the function alive after it returns.",
            file.start_of(expression),
            "Select only the type or the value of the exception.",
        )


def _refuse_unusable_name(file: SourceFile, name: str, function: Node) -> None:
    if not is_identifier(name) or name == "None" or name.startswith("__"):
        raise RefusalError("invalid-variable-name", f"`{name}` is not a name for a variable, or has a special meaning.")
    for scope in function.walk():
        if scope.names is not None and name in scope.names:
            raise RefusalError(
                "variable-name-taken",
                f"The function already uses the name `{name}`.",
                file.start_of(scope),
                "Choose another name.",
            )


def _new_assignment(selection: SelectedExpression, statement: Node, new_name: str) -> TextEdit:
    file = selection.file
    first = _first_token_of_logical_line(file, selection.start)
    starts_line = _starts_with(file, statement, first)
    line = file.line_of(first.start)
    if not starts_line or (line > 1 and file.line_text(line - 1).rstrip().endswith("\\")):
        raise RefusalError(
            "statement-not-supported",
            "The new assignment must go before the statement around the selection, which does not start its own line, "
            "or is an `elif`.",
            file.start_of(statement),
        )
    place = file.line_starts[line - 1]
    indentation = file.text[place : first.start]
    text = file.text[selection.start : selection.end]
    needs_parentheses = "\n" in text or selection.expression.kind == "GeneratorExp"
    if needs_parentheses and not is_in_parentheses(selection):
        text = f"({text})"
    line_break = "\r\n" if "\r\n" in file.text else "\n"
    return file.edit(place, place, f"{indentation}{new_name} = {text}{line_break}")


def _use_of_variable(selection: SelectedExpression, new_name: str) -> TextEdit:
    file = selection.file
    before = " " if re.match(r"\w", file.text[selection.start - 1 : selection.start]) else ""
    after = " " if re.match(r"\w", file.text[selection.end : selection.end + 1]) else ""
    return file.edit(selection.start, selection.end, f"{before}{new_name}{after}")


def _first_token_of_logical_line(file: SourceFile, position: int) -> Token:
    first = None
    for token in file.tokens:
        if token.start > position:
            break
        if token.kind == "NEWLINE":
            first = None
        elif first is None and token.kind not in TRIVIA:
            first = token
    assert first is not None
    return first


def _starts_with(file: SourceFile, statement: Node, first: Token) -> bool:
    start = file.offset_of(file.start_of(statement))
    if statement.kind != "With":
        return start == first.start
    # CPython 2.7 gives the position of what follows `with`, and makes a nested statement of each further item.
    return re.fullmatch(r"with[\s\\]*", file.text[first.start : start]) is not None
