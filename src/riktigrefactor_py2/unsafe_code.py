"""Refuses code whose behavior depends on which function runs it, or that the analysis cannot see through."""

from __future__ import annotations

from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import TRIVIA, SourceFile
from riktigrefactor_py2.syntax_tree import FUNCTION_SCOPES, Node
from riktigrefactor_py2.variables import Use, Variables

CODES_OF_BUILTINS = {
    "eval": "eval-in-function",
    "execfile": "exec-in-function",
    "input": "eval-in-function",
    "locals": "locals-in-function",
    "vars": "vars-in-function",
    "dir": "vars-in-function",
}
HARMLESS_WITH_AN_ARGUMENT = {"vars", "dir"}
BUILTIN_MODULES = {"__builtin__", "__builtins__"}
FRAME_NAMES = {
    "_getframe", "currentframe", "getouterframes", "getinnerframes", "settrace", "setprofile",
    "f_back", "f_locals", "gi_frame", "tb_frame", "_current_frames",
}  # fmt: skip
FRAME_FUNCTIONS_OF_INSPECT = {"stack", "trace"}


def refuse_unsafe_module(file: SourceFile, variables: Variables) -> None:
    _refuse_mixed_indentation(file)
    names_of_inspect = _names_of_module(file.tree, {"inspect"})
    for node in file.tree.walk():
        if node.kind == "ImportFrom":
            for alias in node["names"]:
                _refuse_unsafe_import(file, node, alias["name"])
        elif _inspects_frames(node, names_of_inspect):
            raise RefusalError(
                "frame-inspection", "The file inspects stack frames, which would show the new function.", file.start_of(node)
            )
    for use in variables.uses:
        if use.reads and _is_unsafe_builtin(use) and not _is_called(use.node):
            raise _refusal(file, use.node, use.variable, "is used as a value, so any call may be a call of it")


def refuse_unsafe_function_around(file: SourceFile, node: Node, variables: Variables) -> None:
    outermost = node
    for ancestor in node.ancestors():
        if ancestor.kind in FUNCTION_SCOPES:
            outermost = ancestor
    names_of_builtins = _names_of_module(file.tree, BUILTIN_MODULES)
    for inner in outermost.walk():
        if inner.kind == "Exec":
            raise _refusal(file, inner, "execfile", "is used in the function: exec")
        if inner.kind == "Attribute" and _is_name(inner["value"], names_of_builtins) and inner["attr"] in CODES_OF_BUILTINS:
            raise _refusal(file, inner, inner["attr"], "is used in the function")
    for use in variables.uses_inside([outermost]):
        if use.reads and _is_unsafe_builtin(use) and not _has_a_harmless_argument(use):
            raise _refusal(file, use.node, use.variable, "is called in the function")


def _refusal(file: SourceFile, node: Node, builtin: str, problem: str) -> RefusalError:
    return RefusalError(
        CODES_OF_BUILTINS[builtin],
        f"`{builtin}` {problem}; it can read or change local variables by name.",
        file.start_of(node),
    )


def _refuse_mixed_indentation(file: SourceFile) -> None:
    characters: set[str] = set()
    starts_line = True
    for token in file.tokens:
        if token.kind == "NEWLINE":
            starts_line = True
        elif starts_line and token.kind not in TRIVIA:
            starts_line = False
            line_start = file.line_starts[file.line_of(token.start) - 1]
            characters |= set(file.text[line_start : token.start])
            if characters - {" "} and characters != {"\t"}:
                raise RefusalError(
                    "mixed-indentation", "The file is indented with both tabs and spaces.", file.position_of(token.start)
                )


def _refuse_unsafe_import(file: SourceFile, statement: Node, name: str) -> None:
    if name == "*":
        raise RefusalError(
            "star-import",
            "The file has `import *`, which can give any name a new meaning.",
            file.start_of(statement),
            "Import the names one by one.",
        )
    if name in FRAME_NAMES:
        raise RefusalError("frame-inspection", f"The file imports `{name}`, which inspects frames.", file.start_of(statement))
    if statement["module"] in BUILTIN_MODULES and name in CODES_OF_BUILTINS:
        raise _refusal(file, statement, name, "is imported, so any call may be a call of it")


def _inspects_frames(node: Node, names_of_inspect: set[str]) -> bool:
    if node.kind == "Attribute":
        if _is_name(node["value"], names_of_inspect) and node["attr"] in FRAME_FUNCTIONS_OF_INSPECT:
            return True
        return node["attr"] in FRAME_NAMES
    if node.kind == "ImportFrom" and node["module"] == "inspect":
        return any(alias["name"] in FRAME_FUNCTIONS_OF_INSPECT for alias in node["names"])
    return node.kind == "Str" and node["s"].lstrip("bu")[1:-1] in FRAME_NAMES


def _names_of_module(tree: Node, module_names: set[str]) -> set[str]:
    aliases = [node for node in tree.walk() if node.kind == "alias" and node.parent.kind == "Import"]
    return module_names | {alias["id"] for alias in aliases if alias["name"] in module_names}


def _is_name(node: Node, names: set[str]) -> bool:
    return node.kind == "Name" and node["id"] in names


def _is_unsafe_builtin(use: Use) -> bool:
    return use.owner is None and use.variable in CODES_OF_BUILTINS


def _is_called(name: Node) -> bool:
    return name.parent.kind == "Call" and name.parent["func"] is name


def _has_a_harmless_argument(use: Use) -> bool:
    return use.variable in HARMLESS_WITH_AN_ARGUMENT and _is_called(use.node) and bool(use.node.parent["args"])
