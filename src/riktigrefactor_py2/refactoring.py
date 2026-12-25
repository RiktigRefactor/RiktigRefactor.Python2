"""The library: runs one refactoring as a request asks. The command line is a thin wrapper of it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from riktigrefactor_py2.extract_iife import extract_iife
from riktigrefactor_py2.extract_method import extract_method
from riktigrefactor_py2.extract_variable import extract_variable
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.markers import without_markers
from riktigrefactor_py2.protocol import Position, RefactoringWarning, RefusalError, TextEdit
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


def refactor(request: Request, python2: str | None) -> Success:
    """Changes no file. Raises `RefusalError`."""
    try:
        return _refactor(request, python2)
    except RecursionError as error:
        raise RefusalError("syntax-not-supported", "The code is nested too deeply.") from error


def _refactor(request: Request, python2: str | None) -> Success:
    root, path = request.root, request.path
    if not path.is_file() or not path.is_relative_to(root):
        raise RefusalError("file-not-found", f"{request.file} is not a file in {root}.")
    python27 = Python27(python2)
    data = path.read_bytes()
    file, marked = without_markers(parsed(python27, data), python27)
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
