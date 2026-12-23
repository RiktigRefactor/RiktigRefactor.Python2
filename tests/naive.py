"""Deliberately naive refactorings, which check nothing.

The naive extraction of a function passes every local that is read, and returns nothing,
except that it returns the call when the selection has a `return` and ends its function.
The naive Extract Method also puts the new function after the module's statement around the selection.
The naive Extract Variable puts the assignment before the line where the statement starts.
"""

from __future__ import annotations

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import Position
from riktigrefactor_py2.selection import SelectedExpression, SelectedStatements, selection_at
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import EXPRESSION_KINDS, scope_of
from riktigrefactor_py2.variables import Variables


def naive_extract_iife(file: SourceFile, start: Position, end: Position, python27: Python27) -> bytes:
    selection = selection_at(file, start, end, python27)
    is_statements = isinstance(selection, SelectedStatements)
    names = names_read_by(selection)
    code = file.text[selection.start : selection.end]
    if not is_statements:
        return file.with_replacement(selection.start, selection.end, f"(lambda {names}: {code})({names})")
    line_start = file.line_starts[file.line_of(selection.start) - 1]
    indentation = file.text[line_start : selection.start]
    body = (indentation + code).replace("\n", "\n    ")
    new_text = f"def _extracted1({names}):\n    {body}\n{indentation}{return_if_at_the_end(selection)}_extracted1({names})"
    return file.with_replacement(selection.start, selection.end, new_text)


def naive_extract_method(file: SourceFile, start: Position, end: Position, new_name: str, python27: Python27) -> bytes:
    selection = selection_at(file, start, end, python27)
    is_statements = isinstance(selection, SelectedStatements)
    code = file.text[selection.start : selection.end]
    call = f"{new_name}({names_read_by(selection)})"
    selected = selection.statements[0] if is_statements else selection.expression
    lines_after = [statement.line for statement in file.tree["body"] if statement.line > selected.line]
    place = file.line_starts[lines_after[0] - 1] if lines_after else len(file.text)
    if is_statements:
        indentation = file.text[file.line_starts[file.line_of(selection.start) - 1] : selection.start]
        body = code.replace(f"\n{indentation}", "\n    ")
        returned = return_if_at_the_end(selection)
    else:
        body = f"return ({code})"
        returned = ""
    function = f"def {call}:\n    {body}\n\n"
    text = file.text[: selection.start] + returned + call + file.text[selection.end : place] + function + file.text[place:]
    return file.with_replacement(0, len(file.text), text)


def naive_extract_variable(file: SourceFile, start: Position, end: Position, new_name: str, python27: Python27) -> bytes:
    selection = selection_at(file, start, end, python27)
    assert isinstance(selection, SelectedExpression)
    statement = next(node for node in selection.expression.ancestors() if node.kind not in EXPRESSION_KINDS and node.line)
    line_start = file.line_starts[statement.line - 1]
    line = file.line_text(statement.line)
    indentation = line[: len(line) - len(line.lstrip())]
    assignment = f"{indentation}{new_name} = {file.text[selection.start : selection.end]}\n"
    text = file.text[line_start : selection.start] + new_name + file.text[selection.end :]
    return file.with_replacement(line_start, len(file.text), assignment + text)


def return_if_at_the_end(selection: SelectedStatements) -> str:
    """Also in a generator, where Python 2.7 does not allow it."""
    function = scope_of(selection.statements[0])
    has_return = any(node.kind == "Return" for statement in selection.statements for node in statement.walk())
    is_at_the_end = function.kind == "FunctionDef" and selection.statements[-1] is function["body"][-1]
    return "return " if has_return and is_at_the_end else ""


def names_read_by(selection: SelectedExpression | SelectedStatements) -> str:
    selected = selection.statements if isinstance(selection, SelectedStatements) else [selection.expression]
    reads = [
        use.node["id"]
        for use in Variables(selection.file.tree).uses_inside(selected)
        if use.owner and use.reads and not use.owner.is_inside(selected)
    ]
    return ", ".join(dict.fromkeys(reads))
