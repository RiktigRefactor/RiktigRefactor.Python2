"""Selection markers of the specification's test-case-format.md: `# [text]`, `# [text]#2`, or lines between `# [` and `# ]`."""

from __future__ import annotations

import re

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import Position, RefusalError
from riktigrefactor_py2.source_file import SourceFile, parsed

FIRST_LINE = re.compile(r"#\s*\[\s*")
LAST_LINE = re.compile(r"#\s*\]\s*")
QUOTED_SELECTION = re.compile(r"#\s?\[(?P<text>.+)\](?:#(?P<occurrence>\d+))?\s*")


def without_markers(file: SourceFile, python27: Python27) -> tuple[SourceFile, tuple[Position, Position] | None]:
    """The file without its markers, and the range they mark."""
    ranges: list[tuple[Position, Position]] = []
    kept: list[str] = []
    first_marked_line = None
    comments = {file.line_of(token.start): token.start for token in file.tokens if token.kind == "COMMENT"}
    for number in range(1, len(file.line_starts) + 1):
        line = file.line_text(number)
        if number not in comments:
            kept.append(line)
            continue
        comment_start = comments[number] - file.line_starts[number - 1]
        code, comment = line[:comment_start], line[comment_start:].rstrip("\r\n")
        line_break = line[comment_start + len(comment) :]
        quoted = QUOTED_SELECTION.fullmatch(comment)
        if not code.strip() and FIRST_LINE.fullmatch(comment):
            first_marked_line = len(kept) + 1
        elif not code.strip() and LAST_LINE.fullmatch(comment) and first_marked_line is not None:
            end = Position(len(kept), len(kept[-1].rstrip("\r\n")) + 1)
            ranges.append((Position(first_marked_line, 1), end))
            first_marked_line = None
        elif quoted and code.strip():
            code = code.rstrip()
            start = _nth_index(code, quoted["text"], int(quoted["occurrence"] or 1))
            if start is None:
                kept.append(line)
                continue
            ranges.append((Position(len(kept) + 1, start + 1), Position(len(kept) + 1, start + len(quoted["text"]) + 1)))
            kept.append(code + line_break)
        else:
            kept.append(line)
    if not ranges:
        return file, None
    if len(ranges) > 1:
        raise RefusalError("invalid-selection", "The file has more than one selection marker.", ranges[1][0])
    data = file.byte_order_mark + "".join(kept).encode(file.encoding)
    return parsed(python27, data), ranges[0]


def _nth_index(code: str, text: str, occurrence: int) -> int | None:
    index = -1
    for _ in range(occurrence):
        index = code.find(text, index + 1)
        if index < 0:
            return None
    return index
