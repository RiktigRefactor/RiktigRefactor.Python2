"""`riktig-py2 mcp`: a Model Context Protocol server on stdin and stdout, with the standard library only.

It speaks protocol 2026-07-28, where each request has its version and capabilities in `_meta`, and 2025-11-25, where the
client starts with `initialize`. It keeps no state: each request says by itself which of the two it is.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, BinaryIO

from riktigrefactor_py2.mcp_tools import UnknownToolError, call_tool, tool_definitions
from riktigrefactor_py2.tool_descriptions import INSTRUCTIONS
from riktigrefactor_py2.version import VERSION

Json = dict[str, Any]
MODERN_VERSION = "2026-07-28"
HANDSHAKE_VERSION = "2025-11-25"
VERSION_KEY = "io.modelcontextprotocol/protocolVersion"
CAPABILITIES_KEY = "io.modelcontextprotocol/clientCapabilities"
SERVER_INFO_KEY = "io.modelcontextprotocol/serverInfo"
SERVER_INFO = {"name": "riktig-py2", "version": VERSION}

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
UNSUPPORTED_PROTOCOL_VERSION = -32022


class _ProtocolError(Exception):
    def __init__(self, code: int, message: str, data: Json | None = None):
        super().__init__(message)
        self.code = code
        self.data = data


def serve_standard_streams(python2: str | None) -> None:
    """Only protocol messages reach stdout: anything else that writes to it, a child process too, writes to stderr."""
    sys.stdout.flush()
    protocol = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    try:
        serve(sys.stdin.buffer, protocol, python2)
        protocol.close()
    except OSError:
        # The client closed the output, which Windows does not report as a `BrokenPipeError`.
        # Python flushes the stream again when it exits, which would fail again.
        os.dup2(os.open(os.devnull, os.O_WRONLY), protocol.fileno())


def serve(incoming: BinaryIO, outgoing: BinaryIO, python2: str | None) -> None:
    """Answers each line of `incoming`, one after another, until the input ends."""
    for line in iter(incoming.readline, b""):
        if not line.strip():
            continue
        try:
            message = json.loads(line.decode("utf-8"))
        except (ValueError, RecursionError):
            response: dict[str, Any] | None = _error(None, PARSE_ERROR, "Parse error: a line is not JSON.")
        else:
            response = _response_to(message, python2)
        if response is not None:
            outgoing.write(json.dumps(response).encode("ascii") + b"\n")
            outgoing.flush()


def _response_to(message: Any, python2: str | None) -> Json | None:
    """None for a notification or a response."""
    if not isinstance(message, dict):
        return _error(None, INVALID_REQUEST, "A message is a JSON object.")
    method, request_id = message.get("method"), message.get("id")
    if method is None and ("result" in message or "error" in message):
        return None
    has_usable_id = isinstance(request_id, str | int) and not isinstance(request_id, bool)
    if message.get("jsonrpc") != "2.0" or not isinstance(method, str) or ("id" in message and not has_usable_id):
        return _error(request_id if has_usable_id else None, INVALID_REQUEST, "Not a JSON-RPC 2.0 request.")
    if "id" not in message:
        return None
    params = message.get("params", {})
    if not isinstance(params, dict):
        return _error(request_id, INVALID_PARAMS, "params must be an object.")
    try:
        return {"jsonrpc": "2.0", "id": request_id, "result": _result(method, params, python2)}
    except _ProtocolError as error:
        return _error(request_id, error.code, str(error), error.data)
    except Exception as error:
        return _error(request_id, INTERNAL_ERROR, f"{type(error).__name__}: {error}")


def _error(request_id: str | int | None, code: int, message: str, data: Json | None = None) -> Json:
    error = {"code": code, "message": message} | ({"data": data} if data else {})
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


def _result(method: str, params: Json, python2: str | None) -> Json:
    if method == "initialize":
        return _initialize(params)
    meta = params.get("_meta")
    meta = meta if isinstance(meta, dict) else {}
    is_modern = method == "server/discover" or VERSION_KEY in meta
    if is_modern:
        _check_version_and_capabilities(meta)
    cache_hints = {"ttlMs": 0, "cacheScope": "private"} if is_modern else {}
    if method == "server/discover":
        result = {
            "supportedVersions": [MODERN_VERSION],
            "capabilities": {"tools": {}},
            "instructions": INSTRUCTIONS,
            **cache_hints,
        }
    elif method == "tools/list":
        result = {"tools": tool_definitions(), **cache_hints}
    elif method == "tools/call":
        result = _call(params, python2)
    elif method == "ping" and not is_modern:
        result = {}
    else:
        raise _ProtocolError(METHOD_NOT_FOUND, f"Method not found: {method}")
    if is_modern:
        result |= {"resultType": "complete", "_meta": {SERVER_INFO_KEY: SERVER_INFO}}
    return result


def _initialize(params: Json) -> Json:
    if not isinstance(params.get("protocolVersion"), str):
        raise _ProtocolError(INVALID_PARAMS, "initialize needs a protocolVersion.")
    return {
        "protocolVersion": HANDSHAKE_VERSION,
        "capabilities": {"tools": {}},
        "serverInfo": SERVER_INFO,
        "instructions": INSTRUCTIONS,
    }


def _check_version_and_capabilities(meta: Json) -> None:
    missing = [key for key in (VERSION_KEY, CAPABILITIES_KEY) if key not in meta]
    if missing:
        raise _ProtocolError(INVALID_PARAMS, f"params._meta needs {' and '.join(missing)}.")
    version = meta[VERSION_KEY]
    if not isinstance(version, str):
        raise _ProtocolError(INVALID_PARAMS, f"{VERSION_KEY} must be a string.")
    if version != MODERN_VERSION:
        data = {"supported": [MODERN_VERSION], "requested": version}
        raise _ProtocolError(UNSUPPORTED_PROTOCOL_VERSION, f"Unsupported protocol version: {version}", data)


def _call(params: Json, python2: str | None) -> Json:
    name, arguments = params.get("name"), params.get("arguments", {})
    if not isinstance(name, str) or not isinstance(arguments, dict):
        raise _ProtocolError(INVALID_PARAMS, "tools/call needs a name and an object of arguments.")
    try:
        return call_tool(name, arguments, python2)
    except UnknownToolError as error:
        raise _ProtocolError(INVALID_PARAMS, str(error)) from error
