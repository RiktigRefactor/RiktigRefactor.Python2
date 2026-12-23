"""CPython 2.7 parses the result again, and it must be the original except for the new function and its call."""

from __future__ import annotations

from typing import Any

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import verification_failed
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import Node, is_same_code, scope_of


def verify_expression(file: SourceFile, expression: Node, result: bytes, parameters: list[str], python27: Python27) -> None:
    tree = _parsed(result, python27)
    call = _only_difference(file.tree, tree, [expression])
    _require(isinstance(call, Node) and call.kind == "Call", "the call is missing.")
    function = call["func"]
    _require(function.kind == "Lambda" and is_same_code(function["body"], expression), "the selected code changed.")
    _check_call(call, function, parameters)
    _check_names(file.tree, tree, [expression], function, None)


def verify_statements(
    file: SourceFile,
    statements: list[Node],
    result: bytes,
    name: str,
    parameters: list[str],
    results: list[str],
    python27: Python27,
) -> None:
    tree = _parsed(result, python27)
    replacement = _only_difference(file.tree, tree, statements)
    _require(isinstance(replacement, list) and len(replacement) == 2, "the new function or its call is missing.")
    function, use = replacement
    _require(function.kind == "FunctionDef" and function["id"] == name and not function["decorator_list"], "no function.")
    body = function["body"]
    if results:
        _require(body[-1].kind == "Return" and use.kind == "Assign" and len(use["targets"]) == 1, "nothing is returned.")
        _check_result_list(body[-1]["value"], results, "Load")
        _check_result_list(use["targets"][0], results, "Store")
        body = body[:-1]
    else:
        _require(use.kind == "Expr", "the call is missing.")
    _require(is_same_code(body, statements), "the selected code changed.")
    call = use["value"]
    _require(call.kind == "Call" and call["func"].kind == "Name" and call["func"]["id"] == name, "the call is missing.")
    _check_call(call, function, parameters)
    _check_names(file.tree, tree, statements, function, name)


def _parsed(result: bytes, python27: Python27) -> Node:
    [report] = python27.reports_on([result])
    if "error" in report:
        raise verification_failed(report["error"]["message"])
    return Node(report["tree"])


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise verification_failed(message)


def _only_difference(original: Any, result: Any, selected: list[Node]) -> Any:
    """What `result` has in the place of `selected`; everything else must be the same."""
    found = []

    def compare(old: Any, new: Any) -> None:
        if old is selected[0]:
            found.append(new)
        elif isinstance(old, Node) and isinstance(new, Node) and old.kind == new.kind and old.fields.keys() == new.fields.keys():
            for field in old.fields:
                compare(old[field], new[field])
        elif isinstance(old, list) and isinstance(new, list):
            start = next((index for index, item in enumerate(old) if item is selected[0]), None)
            if start is not None and len(new) != len(old) - len(selected) + 1:
                after = len(old) - start - len(selected)
                found.append(new[start : len(new) - after])
                old, new = old[:start] + old[start + len(selected) :], new[:start] + new[len(new) - after :]
            _require(len(old) == len(new), "code around the selection changed.")
            for one, other in zip(old, new, strict=True):
                compare(one, other)
        else:
            _require(is_same_code(old, new), "code around the selection changed.")

    compare(original, result)
    _require(len(found) == 1, "the selection was not replaced.")
    return found[0]


def _spellings(names: list[Node], context: str) -> list[str]:
    _require(all(name.kind == "Name" and name["ctx"] == context for name in names), "an argument is not a variable.")
    return [name["id"] for name in names]


def _check_result_list(value: Node, results: list[str], context: str) -> None:
    names = value["elts"] if value.kind == "Tuple" else [value]
    _require(_spellings(names, context) == results, "the wrong variables are returned.")


def _check_call(call: Node, function: Node, parameters: list[str]) -> None:
    arguments = function["args"]
    others = [arguments["defaults"], arguments["vararg"], arguments["kwarg"], call["keywords"], call["starargs"], call["kwargs"]]
    _require(not any(others), "the call has other arguments.")
    _require(_spellings(arguments["args"], "Param") == parameters, "the parameters are wrong.")
    _require(_spellings(call["args"], "Load") == parameters, "the arguments are wrong.")


def _check_names(original: Node, result: Node, selected: list[Node], function: Node, new_name: str | None) -> None:
    """Every name must be looked up in the same way as before, and the new function must capture nothing."""
    around = scope_of(selected[0])
    for name, kind in function.names.items():
        _require(kind != "free", f"the new function captures `{name}`.")
        if kind != "local":
            _require(around.names.get(name) in {"global", "declared-global"}, f"`{name}` became global.")

    old_scopes = _scopes_in_order(original, skipped=None)
    new_scopes = _scopes_in_order(result, skipped=function)
    _require([scope.kind for scope in old_scopes] == [scope.kind for scope in new_scopes], "the scopes changed.")
    for old, new in zip(old_scopes, new_scopes, strict=True):
        if old is not around:
            _require(old.names == new.names, "a name changed its meaning.")
            continue
        added = new.names.keys() - old.names.keys()
        _require(added == ({new_name} if new_name else set()), "a name was added.")
        _require(all(old.names[name] == new.names[name] for name in new.names.keys() - added), "a name changed its meaning.")


def _scopes_in_order(node: Node, skipped: Node | None) -> list[Node]:
    scopes = [node] if node.names is not None and node is not skipped else []
    for child in node.children():
        scopes += _scopes_in_order(child, skipped)
    return scopes
