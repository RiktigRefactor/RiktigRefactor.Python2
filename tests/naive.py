"""A deliberately naive Extract IIFE: it passes every local that is read, returns nothing, and checks nothing."""

from __future__ import annotations

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import Position
from riktigrefactor_py2.selection import SelectedStatements, selection_at
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.variables import Variables


def naive_extract_iife(file: SourceFile, start: Position, end: Position, python27: Python27) -> bytes:
    selection = selection_at(file, start, end, python27)
    is_statements = isinstance(selection, SelectedStatements)
    selected = selection.statements if is_statements else [selection.expression]
    reads = [
        use.node["id"]
        for use in Variables(file.tree).uses_inside(selected)
        if use.owner and use.reads and not use.owner.is_inside(selected)
    ]
    names = ", ".join(dict.fromkeys(reads))
    code = file.text[selection.start : selection.end]
    if not is_statements:
        return file.with_replacement(selection.start, selection.end, f"(lambda {names}: {code})({names})")
    line_start = file.line_starts[file.line_of(selection.start) - 1]
    indentation = file.text[line_start : selection.start]
    body = (indentation + code).replace("\n", "\n    ")
    new_text = f"def _extracted1({names}):\n    {body}\n{indentation}_extracted1({names})"
    return file.with_replacement(selection.start, selection.end, new_text)
