"""The suggested commit message of a refactoring: the specification's commit-message-generation.md."""

from __future__ import annotations

import json
from dataclasses import dataclass

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import WarningKind
from riktigrefactor_py2.refactoring import EXPERIMENTAL_OPTION, Success
from riktigrefactor_py2.selection import SelectedExpression, selection_at
from riktigrefactor_py2.syntax_tree import scope_of
from riktigrefactor_py2.version import VERSION

TITLES = {"extract-iife": "Extract IIFE", "extract-method": "Extract Method", "extract-variable": "Extract Variable"}


@dataclass(frozen=True)
class CommitMessage:
    subject: str
    body: str
    trailer: str

    def __str__(self) -> str:
        return f"{self.subject}\n\n{self.body}\n\n{self.trailer}\n"

    def to_json(self) -> dict[str, str]:
        return {"subject": self.subject, "body": self.body, "trailer": self.trailer}


def commit_message(success: Success, python2: str | None) -> CommitMessage:
    """No option of this tool lets it go on where it cannot prove that behavior is preserved, so only warnings matter."""
    prefix = ". r"
    title = TITLES[success.request.refactoring]
    count = len(success.edits)
    change = f"{title} across 1 file ({count} edit{'' if count == 1 else 's'})."
    body = f"Behavior-preserving {change}"
    breaking = _codes(success, WarningKind.SOMETHING_MAY_BREAK)
    outside = _codes(success, WarningKind.CODE_OUTSIDE_MAY_BE_AFFECTED)
    if breaking:
        prefix = "! r"
        body = f"{change}\nBehavior may change: warned {', '.join(sorted(breaking | outside))}."
    elif outside:
        body += f"\nCode outside the workspace may be affected: warned {', '.join(sorted(outside))}."
    trailer = f"{_refactor_trailer(success)}\nRefactor-Tool: riktig-py2 {VERSION}"
    return CommitMessage(f"{prefix} {title}{_names(success, python2)}", body, trailer)


def _codes(success: Success, kind: WarningKind) -> set[str]:
    return {warning.code for warning in success.warnings if warning.kind is kind}


def _names(success: Success, python2: str | None) -> str:
    """What the subject says after the title."""
    around = _name_around_selection(success, python2)
    if success.request.refactoring == "extract-method":
        return f" `{success.request.options['newName']}`" + (f" from `{around}`" if around else "")
    place = f" in `{around}`" if around else ""
    if success.request.refactoring == "extract-variable":
        return f" `{success.request.options['newName']}`{place}"
    return place


def _name_around_selection(success: Success, python2: str | None) -> str:
    """The qualified name of the function whose code the selection is; empty for a lambda of the module."""
    selection = selection_at(success.file, *success.selection, Python27(python2))
    selected = selection.expression if isinstance(selection, SelectedExpression) else selection.statements[0]
    names: list[str] = []
    scope = scope_of(selected)
    while scope.kind != "Module":
        if scope.kind in {"FunctionDef", "ClassDef"}:
            names.insert(0, scope["id"])
        scope = scope_of(scope)
    return ".".join(names)


def _refactor_trailer(success: Success) -> str:
    request = success.request
    start, end = success.selection
    place = f"{request.file_in_results}:{start.line}:{start.column}-{end.line}:{end.column}"
    options = {name: value for name, value in request.options.items() if name != EXPERIMENTAL_OPTION}
    as_json = json.dumps(options, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return f"Refactor: {request.refactoring} python2 {place}" + (f" {as_json}" if options else "")
