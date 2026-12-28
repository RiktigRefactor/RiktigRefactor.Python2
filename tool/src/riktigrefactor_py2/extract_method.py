"""Extract Method: docs/extract-method.md says what it does and why that preserves behavior."""

from __future__ import annotations

import re

from riktigrefactor_py2.extract_iife import (
    Flow,
    end_of_line,
    flow_of_expression,
    flow_of_statements,
    is_in_parentheses,
    is_string_statement,
)
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.name_in_workspace import refuse_name_used_in_workspace, refuse_star_imports
from riktigrefactor_py2.new_name import refuse_unusable_name
from riktigrefactor_py2.protocol import Position, RefusalError, TextEdit
from riktigrefactor_py2.selection import SelectedExpression, SelectedStatements, selection_at
from riktigrefactor_py2.source_file import TRIVIA, SourceFile, Token
from riktigrefactor_py2.unsafe_at_module_level import (
    refuse_code_that_runs_at_exit,
    refuse_dynamic_access_to_globals,
    refuse_private_names,
)
from riktigrefactor_py2.unsafe_code import (
    ProgramAccess,
    refuse_builtins_as_values,
    refuse_frames_reached_from_function_around,
    refuse_mixed_indentation,
)
from riktigrefactor_py2.variables import Variables
from riktigrefactor_py2.verification import verify_method
from riktigrefactor_py2.workspace import Workspace

CONTINUES_A_STATEMENT = {"elif", "else", "except", "finally"}
ENCODING_DECLARATION = re.compile(r"[ \t\f]*#.*coding[:=]")


def extract_method(
    file: SourceFile, start: Position, end: Position, new_name: str, workspace: Workspace, python27: Python27
) -> list[TextEdit]:
    selection = selection_at(file, start, end, python27)
    variables = Variables(file.tree)
    program = ProgramAccess(file, workspace, python27)
    refuse_mixed_indentation(file)
    refuse_builtins_as_values(program)
    if isinstance(selection, SelectedExpression):
        selected = [selection.expression]
        flow = flow_of_expression(selection, variables, program)
    else:
        selected = selection.statements
        if is_string_statement(selected[0]):
            raise RefusalError(
                "docstring-in-selection",
                "The selection starts with a string, which would become the docstring of the new function.",
                file.start_of(selected[0]),
            )
        flow = flow_of_statements(selection, variables, program)
    refuse_private_names(file, selected)
    refuse_frames_reached_from_function_around(program, selected[0])
    refuse_dynamic_access_to_globals(program, selected[0])
    refuse_code_that_runs_at_exit(program, selected[0])
    refuse_unusable_name(file, new_name)
    refuse_star_imports(new_name, program)
    refuse_name_used_in_workspace(new_name, program)

    line = _line_for_function(file, selection)
    line_break = "\r\n" if file.line_text(line).endswith("\r\n") else "\n"
    call = f"{new_name}({', '.join(flow.parameters)})"
    lines = [f"def {call}:", *_body(selection, flow), "", ""]
    place = file.line_starts[line - 1]
    edits = [file.edit(place, place, line_break.join(lines)), _edit_of_selection(selection, flow, call)]
    verify_method(file, selected, file.with_edits(edits), new_name, flow.parameters, flow.results, flow.call_statement, python27)
    return edits


def _edit_of_selection(selection: SelectedExpression | SelectedStatements, flow: Flow, call: str) -> TextEdit:
    file = selection.file
    if isinstance(selection, SelectedExpression):
        before = file.text[selection.start - 1 : selection.start]
        return file.edit(selection.start, selection.end, f" {call}" if re.match(r"\w", before) else call)
    return file.edit(selection.start, end_of_line(file, file.line_of(selection.end)), flow.statement_with(call))


def _body(selection: SelectedExpression | SelectedStatements, flow: Flow) -> list[str]:
    file = selection.file
    unit = "\t" if any(token.kind == "INDENT" and file.text[token.start] == "\t" for token in file.tokens) else "    "
    if isinstance(selection, SelectedExpression):
        text = file.text[selection.start : selection.end]
        needs_parentheses = "\n" in text or selection.expression.kind == "GeneratorExp"
        if needs_parentheses and not is_in_parentheses(selection):
            text = f"({text})"
        return [f"{unit}return {text}"]
    lines = [_moved_lines(selection, unit)]
    if flow.results:
        lines.append(f"{unit}return {', '.join(flow.results)}")
    return lines


def _moved_lines(selection: SelectedStatements, unit: str) -> str:
    """Without the last line break. Lines that start inside a string stay as they are."""
    file = selection.file
    first_line, last_line = file.line_of(selection.start), file.line_of(selection.end)
    indentation = file.text[file.line_starts[first_line - 1] : selection.start]
    strings = [token for token in file.tokens if token.kind == "STRING"]
    text = ""
    for number in range(first_line, last_line + 1):
        start, line = file.line_starts[number - 1], file.line_text(number)
        is_in_string = any(string.start < start < string.end for string in strings)
        text += line if is_in_string or not line.startswith(indentation) else unit + line[len(indentation) :]
    return text.rstrip("\r\n")


def _line_for_function(file: SourceFile, selection: SelectedExpression | SelectedStatements) -> int:
    """The line of the module's statement around the selection, or of the comments directly above it."""
    first = _first_token_of_module_statement(file, selection.start)
    line = file.line_of(first.start)
    continues_line_before = line > 1 and file.line_text(line - 1).rstrip().endswith("\\")
    if continues_line_before or _is_after_semicolon(file, first.start, selection.start):
        raise RefusalError(
            "no-place-for-function",
            "The new function must go before the statement around the selection, which does not start its own line.",
            file.position_of(first.start),
        )
    last_header_line = max((number for number in (1, 2) if _is_header(file, number)), default=0)
    comment_lines = {file.line_of(token.start) for token in file.tokens if _is_unindented_comment(file, token)}
    while line - 1 in comment_lines and line - 1 > last_header_line:
        line -= 1
    return line


def _first_token_of_module_statement(file: SourceFile, position: int) -> Token:
    depth = 0
    starts_line, follows_decorator = True, False
    first = None
    for token in file.tokens:
        if token.start > position:
            break
        depth += (token.kind == "INDENT") - (token.kind == "DEDENT")
        if token.kind == "NEWLINE":
            starts_line = True
        elif token.kind not in TRIVIA and starts_line:
            starts_line = False
            text = file.text[token.start : token.end]
            if depth == 0 and text not in CONTINUES_A_STATEMENT:
                if not follows_decorator:
                    first = token
                follows_decorator = text == "@"
    assert first is not None
    return first


def _is_after_semicolon(file: SourceFile, start: int, end: int) -> bool:
    for token in file.tokens:
        if start <= token.start < end:
            if token.kind == "NEWLINE":
                return False
            if token.kind == "OP" and file.text[token.start : token.end] == ";":
                return True
    return False


def _is_header(file: SourceFile, line: int) -> bool:
    if line > len(file.line_starts):
        return False
    text = file.line_text(line)
    return (line == 1 and text.startswith("#!")) or ENCODING_DECLARATION.match(text) is not None


def _is_unindented_comment(file: SourceFile, token: Token) -> bool:
    return token.kind == "COMMENT" and file.position_of(token.start).column == 1
