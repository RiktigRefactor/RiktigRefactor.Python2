"""The result types of the specification's request-and-result-protocol.md, and the exception that refuses.

Lines and columns are 1-based; columns count Unicode scalar values.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Any


@dataclass(frozen=True, order=True)
class Position:
    line: int
    column: int

    def to_json(self) -> dict[str, int]:
        return {"line": self.line, "column": self.column}


@dataclass(frozen=True)
class TextEdit:
    start: Position
    end: Position
    new_text: str

    def to_json(self, file: str) -> dict[str, Any]:
        return {"file": file, "start": self.start.to_json(), "end": self.end.to_json(), "newText": self.new_text}


class WarningKind(Enum):
    SOMETHING_MAY_BREAK = auto()
    CODE_OUTSIDE_MAY_BE_AFFECTED = auto()
    SOMETHING_ELSE = auto()


@dataclass(frozen=True)
class RefactoringWarning:
    code: str
    message: str
    kind: WarningKind
    """Decides what the commit message says about it."""

    def to_json(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


class RefusalError(Exception):
    """Raised anywhere to refuse. The codes are listed in docs/refusal-codes.md."""

    def __init__(self, code: str, message: str, position: Position | None = None, suggestion: str | None = None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.position = position
        self.suggestion = suggestion

    def to_json(self, file: str) -> dict[str, Any]:
        reason: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.position is not None:
            reason["location"] = {"file": file, "start": self.position.to_json(), "end": self.position.to_json()}
        if self.suggestion is not None:
            reason["suggestion"] = self.suggestion
        return reason


class RequestMistakeError(RefusalError):
    """The request cannot be acted on, which says nothing about the code: the MCP server gives only the message."""


def verification_failed(message: str) -> RefusalError:
    return RefusalError(
        "internal-verification-failed",
        f"The result does not pass verification: {message} This is a bug in the tool; nothing was changed.",
    )
