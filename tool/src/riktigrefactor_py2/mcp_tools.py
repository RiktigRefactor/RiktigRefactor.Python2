"""The tools of the MCP server: their definitions, and what a call does (docs/mcp.md)."""

from __future__ import annotations

import json
from typing import Any

from riktigrefactor_py2.commit_message import commit_message
from riktigrefactor_py2.explanations import UnknownCodeError, explain
from riktigrefactor_py2.protocol import Position, RefusalError, RequestMistakeError
from riktigrefactor_py2.refactoring import (
    EXPERIMENTAL_OPTION,
    CannotWriteError,
    Request,
    refactor,
    refused_to_json,
    write,
)
from riktigrefactor_py2.tool_descriptions import SELECTION_PATTERN, TOOL_DESCRIPTIONS
from riktigrefactor_py2.version import VERSION

Json = dict[str, Any]
ISSUES = "https://github.com/RiktigRefactor/RiktigRefactor.Python2/issues"
TYPES = {
    "object": (dict, "an object"),
    "string": (str, "a string"),
    "boolean": (bool, "true or false"),
    "integer": (int, "an integer"),
}


class UnknownToolError(Exception):
    pass


class _MistakeInArgumentsError(Exception):
    """The message says what to correct."""


def _object(description: str | None, required: tuple[str, ...] = (), **properties: Json) -> Json:
    schema = {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}
    return schema | ({"description": description} if description else {})


def _described(kind: str, description: str) -> Json:
    return {"type": kind, "description": description}


def _position(description: str) -> Json:
    return _object(
        description,
        ("line", "column"),
        line=_described("integer", "The line; the first is 1.") | {"minimum": 1},
        column=_described("integer", "The column, which counts characters; the first is 1.") | {"minimum": 1},
    )


def tool_name(refactoring: str) -> str:
    return refactoring.replace("-", "_")


REFACTORINGS_BY_TOOL = {tool_name(refactoring): refactoring for refactoring in TOOL_DESCRIPTIONS}


def _refactoring_tool(refactoring: str) -> Json:
    described = TOOL_DESCRIPTIONS[refactoring]
    codes = ", ".join(f"`{code}`" for code in described.common_refusals)
    description = (
        f"Experimental, needs options.experimental: true. {described.does}\n"
        f"Use it when: {described.use_when}\n"
        f"Location: {described.location}\n"
        f"Needs: {described.needs}\n"
        f"Common refusals: {codes} (see `explain_refusal`).\n"
        "For Python 2.7 code. It preserves behavior or refuses; prefer it to editing by hand."
    )
    options = {
        "allowCallerInfoChanges": _described(
            "boolean", "Accepted as in other languages. Python 2 has no caller information, so it changes nothing."
        ),
        EXPERIMENTAL_OPTION: _described(
            "boolean",
            "Run this experimental refactoring, which might change behavior in cases that nobody has found yet. "
            "Ask the user first, and review the result.",
        ),
    }
    required_options: tuple[str, ...] = ()
    if described.new_name:
        options = {"newName": _described("string", f"The name of {described.new_name}.")} | options
        required_options = ("newName",)
    location = _object(
        described.location,
        ("file", "selectionPattern"),
        file=_described("string", "The file, relative to the `workspaceRoot` that results give, or absolute."),
        selectionPattern=_described("string", SELECTION_PATTERN),
        start=_position("Where the target starts. Leave it out, with `end`, to let the pattern find the target."),
        end=_position("Just after the last character of the target."),
    )
    input_schema = _object(
        None,
        ("workspace", "location", *(("options",) if required_options else ())),
        workspace=_described("string", "The absolute path of the project's root directory."),
        location=location,
        options=_object("The options of the refactoring.", required_options, **options),
        apply=_described("boolean", "Write the change. By default nothing is written, and the result has the edits."),
    )
    return {"name": tool_name(refactoring), "description": description, "inputSchema": input_schema}


def tool_definitions() -> list[Json]:
    return [
        *(_refactoring_tool(refactoring) for refactoring in TOOL_DESCRIPTIONS),
        {
            "name": "explain_refusal",
            "description": "Says what a refusal code means, and what to do next. Use it when the message and the suggestion "
            "of a refusal are not enough.",
            "inputSchema": _object(None, ("code",), code=_described("string", "The `code` of a reason in a result.")),
        },
        {
            "name": "list_refactorings",
            "description": "Lists the refactorings, what each does, the kind of location it takes, and whether it is "
            "experimental.",
            "inputSchema": _object(None),
        },
    ]


def call_tool(name: str, arguments: Json, python2: str | None) -> Json:
    """The result of `tools/call`. Raises `UnknownToolError`."""
    schemas = {tool["name"]: tool["inputSchema"] for tool in tool_definitions()}
    if name not in schemas:
        raise UnknownToolError(f"Unknown tool: {name}")
    try:
        _check(arguments, schemas[name], "arguments")
        structured = _structured_result(name, arguments, python2)
    except (_MistakeInArgumentsError, UnknownCodeError, CannotWriteError) as error:
        return _text_result(str(error), is_error=True)
    except RequestMistakeError as mistake:
        return _text_result(mistake.message, is_error=True)
    except Exception as error:
        report = f"This is a bug in riktig-py2 {VERSION}. To report it, open an issue: {ISSUES}"
        return _text_result(f"{type(error).__name__}: {error}\n{report}", is_error=True)
    text = json.dumps(structured, ensure_ascii=False)
    return _text_result(text, is_error=structured.get("status") == "refused") | {"structuredContent": structured}


def _text_result(text: str, is_error: bool) -> Json:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def _structured_result(name: str, arguments: Json, python2: str | None) -> Json:
    if name == "explain_refusal":
        return explain(arguments["code"])
    if name == "list_refactorings":
        return {"refactorings": [_listed(refactoring) for refactoring in TOOL_DESCRIPTIONS]}
    request = _request(REFACTORINGS_BY_TOOL[name], arguments)
    try:
        return _run(request, arguments.get("apply", False), python2)
    except RequestMistakeError:
        raise
    except RefusalError as refusal:
        return refused_to_json(request, refusal)


def _listed(refactoring: str) -> Json:
    summary = TOOL_DESCRIPTIONS[refactoring].does
    return {"name": tool_name(refactoring), "summary": summary, "location": "range", "experimental": True}


def _request(refactoring: str, arguments: Json) -> Request:
    location = arguments["location"]
    if ("start" in location) != ("end" in location):
        raise _MistakeInArgumentsError("arguments.location needs both `start` and `end`, or neither.")
    selection = (Position(**location["start"]), Position(**location["end"])) if "start" in location else None
    options = arguments.get("options", {})
    return Request(refactoring, arguments["workspace"], location["file"], selection, location["selectionPattern"], options)


def _run(request: Request, apply: bool, python2: str | None) -> Json:
    if not request.options.get(EXPERIMENTAL_OPTION):
        raise RefusalError(
            "experimental-refactoring",
            f"`{tool_name(request.refactoring)}` is experimental: it might change behavior in cases that nobody has found yet.",
            suggestion='Ask the user, then give "experimental": true in `options`, and review the result.',
        )
    success = refactor(request, python2)
    message = commit_message(success, python2)
    if apply:
        write(success)
    return success.to_json() | {"commit": message.to_json()}


def _check(value: Any, schema: Json, path: str) -> None:
    """Checks the kinds of schema that the definitions use."""
    python_type, description = TYPES[schema["type"]]
    if not isinstance(value, python_type) or (python_type is int and isinstance(value, bool)):
        raise _MistakeInArgumentsError(f"{path} must be {description}.")
    if "minimum" in schema and value < schema["minimum"]:
        raise _MistakeInArgumentsError(f"{path} must be at least {schema['minimum']}.")
    if python_type is not dict:
        return
    properties = schema["properties"]
    for name in value:
        if name not in properties:
            allowed = ", ".join(properties) or "nothing"
            raise _MistakeInArgumentsError(f"{path}.{name} is not an argument; {path} takes: {allowed}.")
    for name in schema["required"]:
        if name not in value:
            raise _MistakeInArgumentsError(f"{path}.{name} is required.")
    for name, item in value.items():
        _check(item, properties[name], f"{path}.{name}")
