"""The `riktig-py2` command. Exit codes: 0 success, 1 refused, 2 error."""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from collections.abc import Sequence

from riktigrefactor_py2.commit_message import commit_message
from riktigrefactor_py2.explanations import UnknownCodeError, explain, text_of
from riktigrefactor_py2.interpreter import ENVIRONMENT_VARIABLE
from riktigrefactor_py2.mcp_server import serve_standard_streams
from riktigrefactor_py2.protocol import Position, RefusalError
from riktigrefactor_py2.refactoring import CannotWriteError, Request, refactor, refused_to_json, write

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
    if options.command == "explain-refusal":
        return _explain_refusal(options.code, options.json)
    if options.command == "mcp":
        serve_standard_streams(options.python2)
        return 0
    request = _request(options)
    try:
        success = refactor(request, options.python2)
        message = commit_message(success, options.python2) if options.commit_message else None
    except RefusalError as refusal:
        return _report_refusal(refusal, request, options.json)
    if options.apply:
        try:
            write(success)
        except CannotWriteError as error:
            print(error, file=sys.stderr)
            return 2

    if options.json:
        _print_json(success.to_json() | ({"commit": message.to_json()} if message else {}))
    else:
        sys.stdout.write(_diff(success.data_read, success.result, success.file.encoding, request.file_in_results))
        if message:
            sys.stdout.write(f"\n{message}")
    return 0


def _explain_refusal(code: str, as_json: bool) -> int:
    try:
        explanation = explain(code)
    except UnknownCodeError as error:
        print(error, file=sys.stderr)
        return 2
    if as_json:
        _print_json(explanation)
    else:
        sys.stdout.write(text_of(explanation))
    return 0


def _request(options: argparse.Namespace) -> Request:
    refactoring_options = {"newName": options.new_name} if "new_name" in options else {}
    return Request(
        options.command, options.workspace, options.file, options.range, options.selection_pattern, refactoring_options, True
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="riktig-py2", description="Behavior-preserving refactorings for Python 2.7 code.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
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
    mcp = commands.add_parser("mcp", help="run an MCP server for AI agents on stdin and stdout")
    _add_python2_option(mcp)
    explain_refusal = commands.add_parser("explain-refusal", help="say what a refusal code means, and what to do next")
    explain_refusal.add_argument("code", metavar="CODE", help="such as evaluation-order-changes")
    explain_refusal.add_argument("--json", action="store_true", help="print the explanation as JSON")
    return parser


def _add_common_options(command: argparse.ArgumentParser) -> None:
    command.add_argument("--workspace", default=".", help="project root directory (default: the current directory)")
    command.add_argument("--file", required=True, help="the file to edit, relative to the workspace")
    command.add_argument("--range", type=_range, metavar="L:C-L:C", help="1-based lines and columns; the end is exclusive")
    command.add_argument("--selection-pattern", metavar="REGEX", help="checks the range, or finds it")
    _add_python2_option(command)
    command.add_argument("--apply", action="store_true", help="write the change instead of only showing it")
    command.add_argument("--json", action="store_true", help="print the result as JSON instead of a diff")
    command.add_argument("--commit-message", action="store_true", help="also give a commit message in Arlo's Commit Notation")


def _add_python2_option(command: argparse.ArgumentParser) -> None:
    command.add_argument("--python2", metavar="PATH", help=f"CPython 2.7.18 (default: {ENVIRONMENT_VARIABLE}, then python2.7)")


def _range(text: str) -> tuple[Position, Position]:
    match = re.fullmatch(r"(\d+):(\d+)-(\d+):(\d+)", text)
    if not match:
        raise argparse.ArgumentTypeError(f"{text!r} is not LINE:COLUMN-LINE:COLUMN")
    start_line, start_column, end_line, end_column = map(int, match.groups())
    return Position(start_line, start_column), Position(end_line, end_column)


def _report_refusal(refusal: RefusalError, request: Request, as_json: bool) -> int:
    if as_json:
        _print_json(refused_to_json(request, refusal))
    else:
        place = f"{request.file_in_results}:{refusal.position.line}:{refusal.position.column}: " if refusal.position else ""
        print(f"{place}refused [{refusal.code}]: {refusal.message}", file=sys.stderr)
        if refusal.suggestion:
            print(refusal.suggestion, file=sys.stderr)
    return 2 if refusal.code in CODES_OF_ERRORS else 1


def _print_json(result: dict[str, object]) -> None:
    print(json.dumps(result, indent=2))


def _diff(old: bytes, new: bytes, encoding: str, name: str) -> str:
    old_lines, new_lines = (re.findall(r"[^\n]*\n|[^\n]+", data.decode(encoding)) for data in (old, new))
    lines = difflib.unified_diff(old_lines, new_lines, f"a/{name}", f"b/{name}")
    return "".join(line if line.endswith("\n") else f"{line}\n\\ No newline at end of file\n" for line in lines)
