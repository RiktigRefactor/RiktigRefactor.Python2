"""`riktig-py2 mcp`, started as a process and spoken to in its protocol, and the descriptions of its tools."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from approvaltests import verify

from riktigrefactor_py2 import mcp_tools
from riktigrefactor_py2.cli import main
from riktigrefactor_py2.commit_message import CommitMessage, commit_message
from riktigrefactor_py2.explanations import EXPLANATIONS
from riktigrefactor_py2.interpreter import ENVIRONMENT_VARIABLE
from riktigrefactor_py2.tool_descriptions import SELECTION_PATTERN, TOOL_DESCRIPTIONS

ROOT = Path(__file__).parents[2]
RUN = ROOT / ("run.cmd" if os.name == "nt" else "run")
ORDER = b"def total(price, qty):\n    return price * qty\n"
REFACTORING_TOOLS = ["extract_iife", "extract_method", "extract_variable"]


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "shop"
    root.mkdir()
    (root / "order.py").write_bytes(ORDER)
    return root


def modern(request_id: int | str, method: str, version: str = "2026-07-28", **params: Any) -> dict[str, Any]:
    meta = {"io.modelcontextprotocol/protocolVersion": version, "io.modelcontextprotocol/clientCapabilities": {}}
    return {"jsonrpc": "2.0", "id": request_id, "method": method, "params": {**params, "_meta": meta}}


def call(tool: str, arguments: dict[str, object], request_id: int = 1) -> dict[str, Any]:
    return modern(request_id, "tools/call", name=tool, arguments=arguments)


def speak(
    *messages: dict[str, object] | str,
    command: tuple[str | Path, ...] = (sys.executable, "-m", "riktigrefactor_py2"),
) -> list[dict[str, Any]]:
    """Starts the server, sends every message, and ends its input; a `str` is sent as it is."""
    lines = [message if isinstance(message, str) else json.dumps(message) for message in messages]
    environment = dict(os.environ, PYTHONPATH=str(ROOT / "tool" / "src"))
    given = "".join(line + "\n" for line in lines).encode()
    completed = subprocess.run([*command, "mcp"], input=given, capture_output=True, env=environment, timeout=120)
    assert completed.returncode == 0, completed.stderr.decode("utf-8", "replace")
    return [json.loads(line) for line in completed.stdout.splitlines()]


def arguments_for(directory: Path, **changes: Any) -> dict[str, object]:
    """Of `extract_variable`."""
    return {
        "workspace": str(directory),
        "location": {"file": "order.py", "selectionPattern": r"return (price \* qty)"},
        "options": {"newName": "subtotal", "experimental": True},
    } | changes


def extract_variable(directory: Path, **changes: Any) -> dict[str, Any]:
    return mcp_tools.call_tool("extract_variable", arguments_for(directory, **changes), None)


def codes_of(result: dict[str, Any]) -> list[str]:
    assert result["isError"] is True
    return [reason["code"] for reason in result["structuredContent"]["reasons"]]


def assert_is_a_mistake(result: dict[str, Any], said: str) -> None:
    assert result["isError"] is True
    assert said in result["content"][0]["text"]
    assert "structuredContent" not in result


def test_a_client_of_2025_11_25(workspace: Path) -> None:
    client = {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}
    initialized, ponged, listed, called = speak(
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": client},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "ping"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "extract_variable", "arguments": arguments_for(workspace, apply=True)},
        },
    )
    assert initialized["result"]["protocolVersion"] == "2025-11-25"
    assert initialized["result"]["capabilities"] == {"tools": {}}
    assert "selectionPattern" in initialized["result"]["instructions"]
    assert ponged == {"jsonrpc": "2.0", "id": 2, "result": {}}
    assert listed["result"].keys() == {"tools"}
    assert called["result"]["structuredContent"]["status"] == "success"
    assert (workspace / "order.py").read_bytes() == b"def total(price, qty):\n    subtotal = price * qty\n    return subtotal\n"


def test_a_client_of_2026_07_28_through_the_run_script(workspace: Path) -> None:
    discovered, listed, called = speak(
        modern(1, "server/discover"),
        modern("two", "tools/list"),
        call("extract_variable", arguments_for(workspace), request_id=3),
        command=(RUN,),
    )
    assert discovered["result"]["supportedVersions"] == ["2026-07-28"]
    assert listed["id"] == "two"
    assert listed["result"]["resultType"] == "complete"
    assert (listed["result"]["ttlMs"], listed["result"]["cacheScope"]) == (0, "private")
    assert called["result"]["structuredContent"]["status"] == "success"


def test_malformed_messages_get_errors_and_the_server_keeps_running() -> None:
    without_capabilities = modern(3, "tools/list")
    del without_capabilities["params"]["_meta"]["io.modelcontextprotocol/clientCapabilities"]
    responses = speak(
        "this is not JSON",
        "[]",
        {"jsonrpc": "2.0", "id": 1},
        modern(2, "no/such/method"),
        without_capabilities,
        modern(4, "tools/list", version="1999-01-01"),
        call("batch", {}, request_id=5),
        {"jsonrpc": "2.0", "method": "notifications/cancelled"},
        modern(6, "tools/list"),
    )
    assert [(response["id"], response.get("error", {}).get("code")) for response in responses] == [
        (None, -32700),
        (None, -32600),
        (1, -32600),
        (2, -32601),
        (3, -32602),
        (4, -32022),
        (5, -32602),
        (6, None),
    ]


def test_the_tools() -> None:
    names = [tool["name"] for tool in mcp_tools.tool_definitions()]
    assert names == [*REFACTORING_TOOLS, "explain_refusal", "list_refactorings"]


def test_the_definition_of_extract_method() -> None:
    [tool] = [tool for tool in mcp_tools.tool_definitions() if tool["name"] == "extract_method"]
    verify(json.dumps(tool, indent=2).replace(SELECTION_PATTERN, "SELECTION_PATTERN"))


def objects_in(schema: dict[str, Any]) -> Iterator[dict[str, Any]]:
    if schema["type"] == "object":
        yield schema
        for inner in schema["properties"].values():
            yield from objects_in(inner)


def test_every_schema_forbids_other_properties_and_describes_each() -> None:
    for tool in mcp_tools.tool_definitions():
        for schema in objects_in(tool["inputSchema"]):
            assert schema["additionalProperties"] is False
            assert all(inner["description"] for inner in schema["properties"].values())


def test_the_descriptions_name_codes_that_exist() -> None:
    assert all(set(described.common_refusals) <= set(EXPLANATIONS) for described in TOOL_DESCRIPTIONS.values())


def test_preview_gives_the_edits_and_the_commit_message_and_writes_nothing(workspace: Path) -> None:
    result = extract_variable(workspace)
    assert result["isError"] is False
    assert [edit["newText"] for edit in result["structuredContent"]["edits"]] == ["    subtotal = price * qty\n", "subtotal"]
    assert result["structuredContent"]["commit"]["subject"] == ". r Extract Variable `subtotal` in `total`"
    assert json.loads(result["content"][0]["text"]) == result["structuredContent"]
    assert (workspace / "order.py").read_bytes() == ORDER


@pytest.mark.parametrize("tool", REFACTORING_TOOLS)
def test_every_refactoring_gives_the_result_of_the_command_line(
    workspace: Path, capsys: pytest.CaptureFixture[str], tool: str
) -> None:
    new_name = {} if tool == "extract_iife" else {"newName": "subtotal"}
    arguments = arguments_for(workspace, options=new_name | {"experimental": True})
    over_mcp = mcp_tools.call_tool(tool, arguments, None)["structuredContent"]

    command = [tool.replace("_", "-"), "--workspace", str(workspace), "--file", "order.py", "--json", "--commit-message"]
    pattern = ["--selection-pattern", r"return (price \* qty)"]
    assert main([*command, *pattern, *(["--new-name", "subtotal"] if new_name else [])]) == 0
    assert over_mcp == json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("tool", REFACTORING_TOOLS)
def test_without_the_opt_in_the_call_is_refused_before_the_workspace_is_looked_for(tool: str) -> None:
    options = {} if tool == "extract_iife" else {"newName": "subtotal"}
    arguments = arguments_for(Path("/no/such/directory"), options=options)
    result = mcp_tools.call_tool(tool, arguments, None)
    assert codes_of(result) == ["experimental-refactoring"]
    assert '"experimental": true' in result["structuredContent"]["reasons"][0]["suggestion"]


def test_a_refusal_is_an_error_with_its_reasons_and_writes_nothing(workspace: Path) -> None:
    result = extract_variable(workspace, options={"newName": "price", "experimental": True}, apply=True)
    assert codes_of(result) == ["variable-name-taken"]
    assert result["structuredContent"]["status"] == "refused"
    assert (workspace / "order.py").read_bytes() == ORDER


RANGE = {"start": {"line": 2, "column": 12}, "end": {"line": 2, "column": 23}}


@pytest.mark.parametrize(
    ("location", "code"),
    [
        ({"selectionPattern": "(cost)"}, "pattern-not-found"),
        ({"selectionPattern": "(price)"}, "pattern-ambiguous"),
        ({"selectionPattern": r"qty \* price", **RANGE}, "selection-pattern-mismatch"),
    ],
)
def test_a_wrong_location_is_refused(workspace: Path, location: dict[str, object], code: str) -> None:
    assert codes_of(extract_variable(workspace, location={"file": "order.py", **location})) == [code]


def test_a_range_and_an_absolute_path(workspace: Path) -> None:
    location = {"file": str(workspace / "order.py"), "selectionPattern": r"price \* qty", **RANGE}
    result = extract_variable(workspace, location=location)["structuredContent"]
    assert {edit["file"] for edit in result["edits"]} == {"order.py"}


def test_markers_in_the_file_are_not_read(workspace: Path) -> None:
    marked = ORDER.replace(b"qty\n", b"qty  # [price]\n")
    (workspace / "order.py").write_bytes(marked)
    extract_variable(workspace, apply=True)
    assert b"return subtotal  # [price]\n" in (workspace / "order.py").read_bytes()


@pytest.mark.parametrize(
    ("changes", "said"),
    [
        ({"options": {"experimental": True}}, "arguments.options.newName is required"),
        ({"options": {"newNmae": "subtotal"}}, "arguments.options.newNmae is not an argument"),
        ({"aply": True}, "arguments.aply is not an argument"),
        ({"apply": "yes"}, "arguments.apply must be true or false"),
        ({"location": {"file": "order.py"}}, "arguments.location.selectionPattern is required"),
        (
            {"location": {"file": "order.py", "selectionPattern": "x", "start": {"line": 0, "column": 1}}},
            "arguments.location.start.line must be at least 1",
        ),
        (
            {"location": {"file": "order.py", "selectionPattern": "x", "start": {"line": 1, "column": 1}}},
            "needs both `start` and `end`",
        ),
        (
            {"location": {"file": "order.py", "selectionPattern": "x", **RANGE, "end": {"line": 99, "column": 1}}},
            "There is no 99:1 in the file",
        ),
        ({"location": {"file": "../outside.py", "selectionPattern": "(x)"}}, "../outside.py is not a file in"),
        ({"workspace": "/no/such/directory"}, "does not exist"),
        ({"workspace": "/no\0such"}, "has a NUL character"),
        ({"workspace": "/no\0such", "options": {"newName": "subtotal"}}, "has a NUL character"),
        ({"location": {"file": "order\0.py", "selectionPattern": "(x)"}}, "has a NUL character"),
    ],
)
def test_a_mistake_in_the_request_says_what_to_correct(workspace: Path, changes: dict[str, Any], said: str) -> None:
    (workspace.parent / "outside.py").write_bytes(ORDER)
    assert_is_a_mistake(extract_variable(workspace, **changes), said)


def test_closing_the_output_ends_the_server_quietly() -> None:
    environment = dict(os.environ, PYTHONPATH=str(ROOT / "tool" / "src"))
    command = [sys.executable, "-m", "riktigrefactor_py2", "mcp"]
    pipe = subprocess.PIPE
    with subprocess.Popen(command, stdin=pipe, stdout=pipe, stderr=pipe, env=environment) as server:
        server.stdout.close()
        _, errors = server.communicate(json.dumps(modern(1, "tools/list")).encode() + b"\n", timeout=120)
    assert (server.returncode, errors) == (0, b"")


def test_a_file_that_changed_meanwhile_is_not_written(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def change_the_file(*arguments: Any) -> CommitMessage:
        (workspace / "order.py").write_bytes(b"changed = True\n")
        return commit_message(*arguments)

    monkeypatch.setattr(mcp_tools, "commit_message", change_the_file)
    assert_is_a_mistake(extract_variable(workspace, apply=True), "order.py changed while the tool worked")
    assert (workspace / "order.py").read_bytes() == b"changed = True\n"


def test_a_file_replaced_meanwhile_by_a_link_out_of_the_workspace_is_not_written(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    outside = workspace.parent / "outside.py"
    outside.write_bytes(ORDER)
    try:
        (workspace / "link.py").symlink_to(outside)
    except OSError:
        pytest.skip("this system does not let the user make links")

    def replace_the_file(*arguments: Any) -> CommitMessage:
        (workspace / "link.py").replace(workspace / "order.py")
        return commit_message(*arguments)

    monkeypatch.setattr(mcp_tools, "commit_message", replace_the_file)
    assert_is_a_mistake(extract_variable(workspace, apply=True), "changed while the tool worked")
    assert outside.read_bytes() == ORDER


def test_without_python_2_the_call_is_refused(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENVIRONMENT_VARIABLE, sys.executable)
    assert codes_of(extract_variable(workspace)) == ["python27-not-usable"]


def test_a_crash_is_an_error_that_says_where_to_report_it(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def crash(*_: object) -> None:
        raise KeyError("boom")

    monkeypatch.setattr(mcp_tools, "refactor", crash)
    result = extract_variable(workspace)
    assert_is_a_mistake(result, "KeyError: 'boom'")
    assert_is_a_mistake(result, "To report it, open an issue: https://github.com/RiktigRefactor/RiktigRefactor.Python2/issues")


def test_explain_refusal() -> None:
    result = mcp_tools.call_tool("explain_refusal", {"code": "too-many-parameters"}, None)
    assert result["isError"] is False
    assert result["structuredContent"]["nextSteps"] == ["Select less."]


def test_explain_refusal_of_an_unknown_code_lists_the_codes() -> None:
    result = mcp_tools.call_tool("explain_refusal", {"code": "no-such-code"}, None)
    assert_is_a_mistake(result, "too-many-parameters")


def test_list_refactorings() -> None:
    result = mcp_tools.call_tool("list_refactorings", {}, None)
    listed = result["structuredContent"]["refactorings"]
    assert [one["name"] for one in listed] == REFACTORING_TOOLS
    assert listed[2] == {
        "name": "extract_variable",
        "summary": TOOL_DESCRIPTIONS["extract-variable"].does,
        "location": "range",
        "experimental": True,
    }
