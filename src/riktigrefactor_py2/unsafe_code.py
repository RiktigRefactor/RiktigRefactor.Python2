"""Refuses code whose behavior depends on which function runs it, or that the analysis cannot see through."""

from __future__ import annotations

import re
from collections.abc import Iterator

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import TRIVIA, SourceFile
from riktigrefactor_py2.syntax_tree import FUNCTION_SCOPES, Node
from riktigrefactor_py2.variables import Use, Variables
from riktigrefactor_py2.workspace import Workspace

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
INSPECTS_FRAMES = re.compile(rf"\b(?:{'|'.join(sorted(FRAME_NAMES))})\b")
MAY_SEE_CALLERS = re.compile(rf"\b(?:{'|'.join(sorted(FRAME_NAMES | {'inspect'} | CODES_OF_BUILTINS.keys()))})\b")


def refuse_unsafe_module(file: SourceFile, variables: Variables) -> None:
    _refuse_mixed_indentation(file)
    for node in file.tree.walk():
        if node.kind == "ImportFrom" and any(alias["name"] == "*" for alias in node["names"]):
            raise RefusalError(
                "star-import",
                "The file has `import *`, which can give any name a new meaning.",
                file.start_of(node),
                "Import the names one by one.",
            )
    for code, message, node in _sights_of_callers(file.tree, variables):
        raise RefusalError(code, f"The file {message}", file.start_of(node))


def refuse_unsafe_workspace(workspace: Workspace, python27: Python27) -> None:
    """A function of another file can also look at the frame that called it, or be `eval` under another name."""
    for other, tree in workspace.other_trees(MAY_SEE_CALLERS, python27):
        if tree is None:
            # It may be Cython. Whether it uses a builtin as a value cannot be told, so only the names of frames count.
            if INSPECTS_FRAMES.search(other.text):
                raise RefusalError(
                    "frame-inspection",
                    f"{other.name} names what inspects stack frames, and CPython 2.7 cannot compile it to tell.",
                )
            continue
        for code, message, _ in _sights_of_callers(tree, Variables(tree)):
            raise RefusalError(code, f"{other.name} {message}")


def _sights_of_callers(tree: Node, variables: Variables) -> Iterator[tuple[str, str, Node]]:
    """Where the code of a file could see or change the variables of a function that calls it: a code, a message, a node."""
    names_of_inspect = names_of_module(tree, {"inspect"})
    for node in tree.walk():
        if node.kind == "ImportFrom":
            for alias in node["names"]:
                if alias["name"] in FRAME_NAMES:
                    yield "frame-inspection", f"imports `{alias['name']}`, which inspects stack frames.", node
                if node["module"] in BUILTIN_MODULES and alias["name"] in CODES_OF_BUILTINS:
                    yield CODES_OF_BUILTINS[alias["name"]], _as_value(alias["name"], "imports"), node
        if _inspects_frames(node, names_of_inspect):
            yield "frame-inspection", "inspects stack frames, which would show the new function or variable.", node
    for use in variables.uses:
        if use.reads and _is_unsafe_builtin(use) and not _is_called(use.node):
            yield CODES_OF_BUILTINS[use.variable], _as_value(use.variable, "uses"), use.node


def _as_value(builtin: str, verb: str) -> str:
    return f"{verb} `{builtin}` as a value, so any call may be a call of it; it can read or change local variables by name."


def refuse_unsafe_function_around(file: SourceFile, node: Node, variables: Variables) -> None:
    outermost = node
    for ancestor in node.ancestors():
        if ancestor.kind in FUNCTION_SCOPES:
            outermost = ancestor
    names_of_builtins = names_of_module(file.tree, BUILTIN_MODULES)
    for inner in outermost.walk():
        if inner.kind == "Exec":
            raise _refusal(file, inner, "execfile", "is used in the function: exec")
        if inner.kind == "Attribute" and is_name(inner["value"], names_of_builtins) and inner["attr"] in CODES_OF_BUILTINS:
            raise _refusal(file, inner, inner["attr"], "is used in the function")
    for use in variables.uses_inside([outermost]):
        if use.reads and _is_unsafe_builtin(use) and not has_a_harmless_argument(use):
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


def _inspects_frames(node: Node, names_of_inspect: set[str]) -> bool:
    if node.kind == "Attribute":
        if is_name(node["value"], names_of_inspect) and node["attr"] in FRAME_FUNCTIONS_OF_INSPECT:
            return True
        return node["attr"] in FRAME_NAMES
    if node.kind == "ImportFrom" and node["module"] == "inspect":
        return any(alias["name"] in FRAME_FUNCTIONS_OF_INSPECT for alias in node["names"])
    return node.kind == "Str" and node["s"].lstrip("bu")[1:-1] in FRAME_NAMES


def names_of_module(tree: Node, module_names: set[str]) -> set[str]:
    aliases = [node for node in tree.walk() if node.kind == "alias" and node.parent.kind == "Import"]
    return module_names | {alias["id"] for alias in aliases if alias["name"] in module_names}


def is_name(node: Node, names: set[str]) -> bool:
    return node.kind == "Name" and node["id"] in names


def _is_unsafe_builtin(use: Use) -> bool:
    return use.owner is None and use.variable in CODES_OF_BUILTINS


def _is_called(name: Node) -> bool:
    return name.parent.kind == "Call" and name.parent["func"] is name


def has_a_harmless_argument(use: Use) -> bool:
    return use.variable in HARMLESS_WITH_AN_ARGUMENT and _is_called(use.node) and bool(use.node.parent["args"])
