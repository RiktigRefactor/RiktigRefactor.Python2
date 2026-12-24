"""The `riktig-py2` command. Exit codes: 0 success, 1 refused, 2 error."""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from riktigrefactor_py2.extract_iife import extract_iife
from riktigrefactor_py2.extract_method import extract_method
from riktigrefactor_py2.extract_variable import extract_variable
from riktigrefactor_py2.interpreter import ENVIRONMENT_VARIABLE, Python27
from riktigrefactor_py2.markers import without_markers
from riktigrefactor_py2.protocol import Position, RefusalError, TextEdit
from riktigrefactor_py2.selection_pattern import check_pattern, range_found_by_pattern
from riktigrefactor_py2.source_file import SourceFile, parsed
from riktigrefactor_py2.workspace import Workspace

CODES_OF_ERRORS = {
    "file-not-found",
    "file-not-parseable",
    "python27-not-usable",
    "unsupported-encoding",
}


def main(arguments: Sequence[str] | None = None) -> int:
    options = _parser().parse_args(arguments)
    for stream in (sys.stdout, sys.stderr):
        # On Windows, a pipe would get the locale's encoding and other line breaks than the file has.
        stream.reconfigure(encoding="utf-8", newline="\n")
    root = Path(options.workspace).resolve()
    path = (root / options.file).resolve()
    name = path.relative_to(root).as_posix() if path.is_relative_to(root) else options.file
    try:
        file, edits = _refactor(options, root, path)
    except RefusalError as refusal:
        return _report_refusal(refusal, root, name, options.json)
    except RecursionError:
        too_deep = RefusalError("syntax-not-supported", "The code is nested too deeply.")
        return _report_refusal(too_deep, root, name, options.json)

    result = file.with_edits(edits)
    if options.json:
        changes = [edit.to_json(name) for edit in edits]
        _print_json({"status": "success", "workspaceRoot": str(root), "edits": changes, "warnings": []})
    else:
        sys.stdout.write(_diff(path.read_bytes(), result, file.encoding, name))
    if options.apply:
        path.write_bytes(result)
    return 0


def _refactor(options: argparse.Namespace, root: Path, path: Path) -> tuple[SourceFile, list[TextEdit]]:
    if not path.is_file() or not path.is_relative_to(root):
        raise RefusalError("file-not-found", f"{options.file} is not a file in {root}.")
    python27 = Python27(options.python2)
    file, selected = without_markers(parsed(python27, path.read_bytes()), python27)
    selected = options.range or selected
    if selected is None:
        if options.selection_pattern is None:
            raise RefusalError("invalid-selection", "Give --range, --selection-pattern, or a marker in the file.")
        selected = range_found_by_pattern(file, options.selection_pattern)
    start, end = selected
    if options.selection_pattern is not None:
        check_pattern(file, start, end, options.selection_pattern)
    workspace = Workspace(root, path)
    if options.refactoring == "extract-method":
        return file, extract_method(file, start, end, options.new_name, workspace, python27)
    if options.refactoring == "extract-variable":
        return file, extract_variable(file, start, end, options.new_name, workspace, python27)
    return file, extract_iife(file, start, end, workspace, python27)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="riktig-py2", description="Behavior-preserving refactorings for Python 2.7 code.")
    commands = parser.add_subparsers(dest="refactoring", required=True, metavar="REFACTORING")
    _add_common_options(
        commands.add_parser(
            "extract-iife", help="wrap an expression in a called lambda, or statements in a called nested function"
        )
    )
    method = commands.add_parser("extract-method", help="move an expression or statements into a new function of the module")
    method.add_argument("--new-name", required=True, metavar="NAME", help="the name of the new function")
    _add_common_options(method)
    variable = commands.add_parser("extract-variable", help="assign an expression to a new local variable before its statement")
    variable.add_argument("--new-name", required=True, metavar="NAME", help="the name of the new variable")
    _add_common_options(variable)
    return parser


def _add_common_options(command: argparse.ArgumentParser) -> None:
    command.add_argument("--workspace", default=".", help="project root directory (default: the current directory)")
    command.add_argument("--file", required=True, help="the file to edit, relative to the workspace")
    command.add_argument("--range", type=_range, metavar="L:C-L:C", help="1-based lines and columns; the end is exclusive")
    command.add_argument("--selection-pattern", metavar="REGEX", help="checks the range, or finds it")
    command.add_argument("--python2", metavar="PATH", help=f"CPython 2.7.18 (default: {ENVIRONMENT_VARIABLE}, then python2.7)")
    command.add_argument("--apply", action="store_true", help="write the change instead of only showing it")
    command.add_argument("--json", action="store_true", help="print the result as JSON instead of a diff")


def _range(text: str) -> tuple[Position, Position]:
    match = re.fullmatch(r"(\d+):(\d+)-(\d+):(\d+)", text)
    if not match:
        raise argparse.ArgumentTypeError(f"{text!r} is not LINE:COLUMN-LINE:COLUMN")
    start_line, start_column, end_line, end_column = map(int, match.groups())
    return Position(start_line, start_column), Position(end_line, end_column)


def _report_refusal(refusal: RefusalError, root: Path, name: str, as_json: bool) -> int:
    if as_json:
        _print_json({"status": "refused", "workspaceRoot": str(root), "reasons": [refusal.to_json(name)]})
    else:
        place = f"{name}:{refusal.position.line}:{refusal.position.column}: " if refusal.position else ""
        print(f"{place}refused [{refusal.code}]: {refusal.message}", file=sys.stderr)
        if refusal.suggestion:
            print(refusal.suggestion, file=sys.stderr)
    return 2 if refusal.code in CODES_OF_ERRORS else 1


def _print_json(result: dict) -> None:
    print(json.dumps(result, indent=2))


def _diff(old: bytes, new: bytes, encoding: str, name: str) -> str:
    old_lines, new_lines = (re.findall(r"[^\n]*\n|[^\n]+", data.decode(encoding)) for data in (old, new))
    lines = difflib.unified_diff(old_lines, new_lines, f"a/{name}", f"b/{name}")
    return "".join(line if line.endswith("\n") else f"{line}\n\\ No newline at end of file\n" for line in lines)
