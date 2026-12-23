"""Refuses code that would behave differently in a function of the module, which is found through a global variable."""

from __future__ import annotations

import re

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.new_name import Workspace, other_python_files
from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import Node, scope_of
from riktigrefactor_py2.unsafe_code import (
    BUILTIN_MODULES,
    CODES_OF_BUILTINS,
    HARMLESS_WITH_AN_ARGUMENT,
    has_a_harmless_argument,
    is_name,
    names_of_module,
)
from riktigrefactor_py2.variables import Variables

READS_NAMESPACE = set(CODES_OF_BUILTINS) | {"globals"}
REACHES_NAMESPACE_OR_CODE = {
    "__main__", "func_code", "func_globals", "__code__", "__globals__", "FunctionType", "LambdaType", "getmodule",
}  # fmt: skip
MAKES_WEAK_REFERENCE = {"ref", "proxy"}
RUNS_AT_EXIT = re.compile(r"\b(?:__del__|weakref|yield)\b")
PRIVATE_NAME = re.compile(r"__\w*(?<!__)")
SPECIAL_NAME = re.compile(r"__\w+__")
FIELDS_WITH_NAMES = ("id", "attr", "asname", "name")


def refuse_dynamic_access_to_module(file: SourceFile, variables: Variables) -> None:
    for use in variables.uses:
        if use.reads and use.owner is None and use.variable in READS_NAMESPACE and not has_a_harmless_argument(use):
            raise _dynamic_access(file, use.node, use.variable)
    names_of_builtins = names_of_module(file.tree, BUILTIN_MODULES)
    names_of_sys = names_of_module(file.tree, {"sys"})
    for node in file.tree.walk():
        if node.kind == "Exec":
            raise _dynamic_access(file, node, "exec")
        if node.kind == "Attribute":
            is_builtin = is_name(node["value"], names_of_builtins) and node["attr"] in READS_NAMESPACE - HARMLESS_WITH_AN_ARGUMENT
            if is_builtin or (is_name(node["value"], names_of_sys) and node["attr"] == "modules"):
                raise _dynamic_access(file, node, node["attr"])
        if node.kind == "alias" and node["name"] in {"globals", "modules"}:
            raise _dynamic_access(file, node, node["name"])
        for name in _spelled_names(node):
            if name in REACHES_NAMESPACE_OR_CODE:
                raise _dynamic_access(file, node, name)


def refuse_private_names(file: SourceFile, selected: list[Node]) -> None:
    """CPython replaces `__x` by `_C__x` in a class `C`, but not outside it."""
    if not any(ancestor.kind == "ClassDef" for ancestor in selected[0].ancestors()):
        return
    for root in selected:
        for node in root.walk():
            for name in _spelled_names(node):
                if PRIVATE_NAME.fullmatch(name):
                    raise RefusalError(
                        "private-name-in-class", f"`{name}` is private to the class, and has another name outside it.",
                        file.start_of(node), "Use Extract Non-capturing Lambda / IIFE.",
                    )  # fmt: skip


def refuse_code_that_runs_at_exit(file: SourceFile, selected: Node, workspace: Workspace, python27: Python27) -> None:
    """When the interpreter exits, CPython 2.7 sets global variables to None, and that can still run code.

    Any Python file of the workspace can have that code, and call the selection through a method.
    Functions are followed by name, and special methods are taken to be called by anything.
    """
    trees = _trees_of_workspace(file, selected, workspace, RUNS_AT_EXIT, python27)
    for name, tree in trees.items():
        for node in tree.walk():
            if "__del__" in _spelled_names(node):
                raise _runs_at_exit(file, selected, f"`__del__` in {name}")
            if node.kind == "Call" and len(node["args"]) > 1 and MAKES_WEAK_REFERENCE & set(_spelled_names(node["func"])):
                raise _runs_at_exit(file, selected, f"a callback of a weak reference in {name}")
    if not any(_interrupted_generators(tree) for tree in trees.values()):
        return
    # A function of any file can be between the generator and the selection.
    trees = _trees_of_workspace(file, selected, workspace, re.compile(""), python27)
    functions = [node for tree in trees.values() for node in tree.walk() if node.kind == "FunctionDef"]
    reached: set[Node] = set()
    waiting = [generator for tree in trees.values() for generator in _interrupted_generators(tree)]
    while waiting:
        code = waiting.pop()
        if code in reached:
            continue
        reached.add(code)
        names = {name for node in code.walk() for name in _spelled_names(node)}
        waiting += [function for function in functions if function["id"] in names or SPECIAL_NAME.fullmatch(function["id"])]
    around = [node for node in selected.ancestors() if node.kind == "FunctionDef"]
    if not around or not reached.isdisjoint(around):
        raise _runs_at_exit(file, selected, "a generator with `yield` in a `try` or `with`")


def _trees_of_workspace(
    file: SourceFile, selected: Node, workspace: Workspace, mentions: re.Pattern[str], python27: Python27
) -> dict[str, Node]:
    """By name; the edited file and the other Python files whose text matches."""
    trees = {"this file": file.tree}
    for name, text, tree in other_python_files(workspace, mentions, python27):
        if tree is not None:
            trees[name] = tree
        elif RUNS_AT_EXIT.search(text):
            raise _runs_at_exit(file, selected, f"{name}, which CPython 2.7 cannot compile to tell")
    return trees


def _interrupted_generators(tree: Node) -> list[Node]:
    return [scope_of(node) for node in tree.walk() if node.kind == "Yield" and _is_interrupted_at_exit(node)]


def _is_interrupted_at_exit(node: Node) -> bool:
    function = scope_of(node)
    return any(
        ancestor.kind in {"TryExcept", "TryFinally", "With"} and scope_of(ancestor) is function for ancestor in node.ancestors()
    )


def _runs_at_exit(file: SourceFile, node: Node, what: str) -> RefusalError:
    return RefusalError(
        "may-run-at-interpreter-exit",
        f"The selection may run from {what} when the interpreter exits, and the new function may be gone by then.",
        file.start_of(node),
        "Use Extract Non-capturing Lambda / IIFE.",
    )


def _dynamic_access(file: SourceFile, node: Node, name: str) -> RefusalError:
    return RefusalError(
        "dynamic-access-possible",
        f"The file uses `{name}`, which can find global variables by a computed name, or run code with other ones.",
        file.start_of(node),
    )


def _spelled_names(node: Node) -> list[str]:
    values = [node.fields.get(field) for field in FIELDS_WITH_NAMES]
    return [value for value in values if isinstance(value, str)]
