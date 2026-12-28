"""`selectionPattern`: checking a location, and finding one (the specification's request-and-result-protocol.md)."""

from __future__ import annotations

import re

from riktigrefactor_py2.protocol import Position, RefusalError
from riktigrefactor_py2.source_file import SourceFile

Span = tuple[int, int]


def range_found_by_pattern(file: SourceFile, selection_pattern: str) -> tuple[Position, Position]:
    pattern = _compiled(selection_pattern)
    if pattern.groups != 1:
        raise RefusalError("invalid-selection-pattern", "To find the location, the pattern needs one capturing group.")
    spans = [match.span(1) for match in pattern.finditer(_with_newlines(file.text)) if match.start(1) >= 0]
    if not spans:
        raise RefusalError("pattern-not-found", f"{selection_pattern!r} matches nowhere in the file.")
    if len(spans) > 1:
        raise RefusalError("pattern-ambiguous", f"{selection_pattern!r} matches at {_places(file, spans)}.")
    start, end = (file.position_of(_offset_in_file(file, offset)) for offset in spans[0])
    return start, end


def check_pattern(file: SourceFile, start: Position, end: Position, selection_pattern: str) -> None:
    pattern = _compiled(selection_pattern)
    text = _with_newlines(file.text)
    selected = tuple(len(_with_newlines(file.text[: file.offset_of(position)])) for position in (start, end))
    if pattern.groups == 0:
        matches = pattern.fullmatch(text[slice(*selected)]) is not None
        spans = [match.span() for match in pattern.finditer(text)]
    else:
        found = (pattern.match(text, index) for index in range(len(text) + 1))
        spans = sorted({match.span(1) for match in found if match and match.start(1) >= 0})
        matches = selected in spans
    if not matches:
        elsewhere = f"It matches at {_places(file, spans)}." if spans else "It matches nowhere in the file."
        raise RefusalError(
            "selection-pattern-mismatch",
            f"{selection_pattern!r} does not describe the selected text {text[slice(*selected)][:200]!r}. {elsewhere}",
            start,
            "Correct the line and column.",
        )


def _compiled(selection_pattern: str) -> re.Pattern[str]:
    try:
        pattern = re.compile(selection_pattern, re.DOTALL | re.MULTILINE)
    except re.error as error:
        raise RefusalError("invalid-selection-pattern", f"The pattern is not a regular expression: {error}.") from error
    if pattern.groups > 1:
        raise RefusalError("invalid-selection-pattern", "The pattern has more than one capturing group.")
    return pattern


def _with_newlines(text: str) -> str:
    return text.replace("\r\n", "\n")


def _offset_in_file(file: SourceFile, offset: int) -> int:
    """The offset in the file of an offset in its text with "\\n" for each line break."""
    line = _with_newlines(file.text).count("\n", 0, offset)
    return offset + file.text.count("\r\n", 0, file.line_starts[line])


def _places(file: SourceFile, spans: list[Span]) -> str:
    starts = [file.position_of(_offset_in_file(file, start)) for start, _ in spans[:10]]
    return ", ".join(f"{position.line}:{position.column}" for position in starts)
