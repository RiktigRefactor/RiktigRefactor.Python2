"""Deliberately naive refactorings: they pass every local that is read, return nothing, and check nothing.

The naive Extract Method also puts the new function after the module's statement around the selection.
"""

from __future__ import annotations

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import Position
from riktigrefactor_py2.selection import SelectedExpression, SelectedStatements, selection_at
from riktigrefactor_py2.source_file import SourceFile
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
    new_text = f"def _extracted1({names}):\n    {body}\n{indentation}_extracted1({names})"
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
    else:
        body = f"return ({code})"
    function = f"def {call}:\n    {body}\n\n"
    text = file.text[: selection.start] + call + file.text[selection.end : place] + function + file.text[place:]
    return file.with_replacement(0, len(file.text), text)


def names_read_by(selection: SelectedExpression | SelectedStatements) -> str:
    selected = selection.statements if isinstance(selection, SelectedStatements) else [selection.expression]
    reads = [
        use.node["id"]
        for use in Variables(selection.file.tree).uses_inside(selected)
        if use.owner and use.reads and not use.owner.is_inside(selected)
    ]
    return ", ".join(dict.fromkeys(reads))
