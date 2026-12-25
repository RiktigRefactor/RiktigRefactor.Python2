"""The library: runs one refactoring as a request asks. The command line and the MCP server are thin wrappers of it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from riktigrefactor_py2.extract_iife import extract_iife
from riktigrefactor_py2.extract_method import extract_method
from riktigrefactor_py2.extract_variable import extract_variable
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.markers import without_markers
from riktigrefactor_py2.protocol import Position, RefactoringWarning, RefusalError, RequestMistakeError, TextEdit
from riktigrefactor_py2.selection_pattern import check_pattern, range_found_by_pattern
from riktigrefactor_py2.source_file import SourceFile, parsed
from riktigrefactor_py2.workspace import Workspace

EXPERIMENTAL_OPTION = "experimental"


@dataclass(frozen=True)
class Request:
    refactoring: str
    workspace: str
    file: str
    """Relative to the workspace, or absolute."""
    selection: tuple[Position, Position] | None
    selection_pattern: str | None
    options: dict[str, Any]
    """The protocol's `options`, as the request gave them."""
    reads_markers: bool = False

    def __post_init__(self) -> None:
        if "\0" in self.workspace or "\0" in self.file:
            raise RequestMistakeError("file-not-found", "The path of the workspace or the file has a NUL character.")

    @property
    def root(self) -> Path:
        return Path(self.workspace).resolve()

    @property
    def path(self) -> Path:
        return (self.root / self.file).resolve()

    @property
    def file_in_results(self) -> str:
        return self.path.relative_to(self.root).as_posix() if self.path.is_relative_to(self.root) else self.file


@dataclass(frozen=True)
class Success:
    request: Request
    data_read: bytes
    file: SourceFile
    """Without selection markers; the selection and the edits are in this text."""
    selection: tuple[Position, Position]
    edits: list[TextEdit]
    warnings: tuple[RefactoringWarning, ...] = ()
    """No refactoring of this tool gives any yet."""

    @property
    def result(self) -> bytes:
        return self.file.with_edits(self.edits)

    def to_json(self) -> dict[str, Any]:
        return {
            "status": "success",
            "workspaceRoot": str(self.request.root),
            "edits": [edit.to_json(self.request.file_in_results) for edit in self.edits],
            "warnings": [warning.to_json() for warning in self.warnings],
        }


def refused_to_json(request: Request, refusal: RefusalError) -> dict[str, Any]:
    reasons = [refusal.to_json(request.file_in_results)]
    return {"status": "refused", "workspaceRoot": str(request.root), "reasons": reasons}


class CannotWriteError(Exception):
    pass


def write(success: Success) -> None:
    """Raises `CannotWriteError`, and writes nothing, when the file changed since the tool read it or cannot be written."""
    path, result = success.request.path, success.result
    try:
        if not path.is_relative_to(success.request.root) or path.read_bytes() != success.data_read:
            raise CannotWriteError(f"{path} changed while the tool worked, so it was not written. Try again.")
        path.write_bytes(result)
    except OSError as error:
        raise CannotWriteError(f"{path} cannot be written: {error.strerror}.") from error


def refactor(request: Request, python2: str | None) -> Success:
    """Changes no file. Raises `RefusalError`."""
    try:
        return _refactor(request, python2)
    except RecursionError as error:
        raise RefusalError("syntax-not-supported", "The code is nested too deeply.") from error


def _refactor(request: Request, python2: str | None) -> Success:
    root, path = request.root, request.path
    if not root.is_dir():
        raise RequestMistakeError("file-not-found", f"The workspace directory {root} does not exist.")
    if not path.is_file() or not path.is_relative_to(root):
        raise RequestMistakeError("file-not-found", f"{request.file} is not a file in {root}.")
    python27 = Python27(python2)
    data = path.read_bytes()
    file, marked = parsed(python27, data), None
    if request.reads_markers:
        file, marked = without_markers(file, python27)
    selection = request.selection or marked
    if selection is None:
        if request.selection_pattern is None:
            raise RefusalError("invalid-selection", "Give --range, --selection-pattern, or a marker in the file.")
        selection = range_found_by_pattern(file, request.selection_pattern)
    start, end = selection
    if request.selection_pattern is not None:
        check_pattern(file, start, end, request.selection_pattern)
    workspace = Workspace(root, path)
    if request.refactoring == "extract-method":
        edits = extract_method(file, start, end, request.options["newName"], workspace, python27)
    elif request.refactoring == "extract-variable":
        edits = extract_variable(file, start, end, request.options["newName"], workspace, python27)
    else:
        edits = extract_iife(file, start, end, workspace, python27)
    return Success(request, data, file, selection, edits)
