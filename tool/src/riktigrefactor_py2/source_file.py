"""A Python 2.7 source file: its text, and what CPython 2.7 reports about it."""

from __future__ import annotations

import codecs
from dataclasses import dataclass
from functools import cached_property
from typing import Any

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import Position, RefusalError, RequestMistakeError, TextEdit
from riktigrefactor_py2.syntax_tree import Node

TRIVIA = {"COMMENT", "NL", "NEWLINE", "INDENT", "DEDENT", "ENDMARKER"}


@dataclass(frozen=True)
class Token:
    kind: str
    start: int
    end: int


class SourceFile:
    """Offsets count characters of `text`, which leaves out a byte order mark."""

    def __init__(self, data: bytes, report: dict[str, Any]):
        if "error" in report:
            error = report["error"]
            raise RefusalError(error["code"], error["message"], Position(error["line"], 1))
        self.data = data
        self.encoding: str = report["encoding"]
        self.byte_order_mark = codecs.BOM_UTF8 if data.startswith(codecs.BOM_UTF8) else b""
        self.text = data[len(self.byte_order_mark) :].decode(self.encoding)
        self.line_starts = [0]
        for line in self.text.split("\n")[:-1]:
            self.line_starts.append(self.line_starts[-1] + len(line) + 1)
        self.tree = Node(report["tree"])
        self._reported_tokens = report["tokens"]

    @cached_property
    def tokens(self) -> list[Token]:
        return [
            Token(kind, self._offset(start_line, start, self.encoding), self._offset(end_line, end, self.encoding))
            for kind, start_line, start, end_line, end in self._reported_tokens
        ]

    def _offset(self, line: int, byte_column: int, encoding: str) -> int:
        if line > len(self.line_starts):
            return len(self.text)
        before = self.line_text(line).encode(encoding)[:byte_column]
        return self.line_starts[line - 1] + len(before.decode(encoding))

    def line_text(self, line: int) -> str:
        """Includes the line break."""
        end = self.line_starts[line] if line < len(self.line_starts) else len(self.text)
        return self.text[self.line_starts[line - 1] : end]

    def line_of(self, offset: int) -> int:
        return self.text.count("\n", 0, offset) + 1

    def offset_of(self, position: Position) -> int:
        if 1 <= position.line <= len(self.line_starts):
            line = self.line_text(position.line).rstrip("\r\n")
            if 1 <= position.column <= len(line) + 1:
                return self.line_starts[position.line - 1] + position.column - 1
        raise RequestMistakeError("invalid-selection", f"There is no {position.line}:{position.column} in the file.")

    def position_of(self, offset: int) -> Position:
        line = self.line_of(offset)
        return Position(line, offset - self.line_starts[line - 1] + 1)

    def start_of(self, node: Node) -> Position:
        node = node.with_position()
        if node.line is None:
            return Position(1, 1)
        return self.position_of(self._offset(node.line, node.utf8_column, "utf-8"))

    def with_replacement(self, start: int, end: int, new_text: str) -> bytes:
        text = self.text[:start] + new_text + self.text[end:]
        return self.byte_order_mark + text.encode(self.encoding)

    def with_edits(self, edits: list[TextEdit]) -> bytes:
        text = self.text
        for edit in sorted(edits, key=lambda edit: edit.start, reverse=True):
            text = text[: self.offset_of(edit.start)] + edit.new_text + text[self.offset_of(edit.end) :]
        return self.byte_order_mark + text.encode(self.encoding)

    def edit(self, start: int, end: int, new_text: str) -> TextEdit:
        return TextEdit(self.position_of(start), self.position_of(end), new_text)


def parsed(python27: Python27, data: bytes) -> SourceFile:
    [report] = python27.reports_on([data])
    return SourceFile(data, report)
