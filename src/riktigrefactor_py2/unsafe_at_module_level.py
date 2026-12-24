"""Refuses code that would behave differently in a function of the module, which is found through a global variable."""

from __future__ import annotations

import re

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import Node, scope_of
from riktigrefactor_py2.unsafe_code import ProgramAccess
from riktigrefactor_py2.workspace import Workspace

MAKES_WEAK_REFERENCE = {"ref", "proxy"}
RUNS_AT_EXIT = re.compile(r"\b(?:__del__|weakref|yield)\b")
SPECIAL_NAME = re.compile(r"__\w+__")
PRIVATE_NAME = re.compile(r"__\w*(?<!__)")
FIELDS_WITH_NAMES = ("id", "attr", "asname", "name")


def refuse_dynamic_access_to_globals(program: ProgramAccess) -> None:
    """Refuses a program that may list the names of the module, find one by its spelling, or set one."""
    everywhere = program.everywhere()
    for name, access in everywhere:
        for use in access.reaches_any_globals:
            raise program.refusal(name, use, "it could find or list the names of the module")
        if access.uses_as_value(program.workspace.edited_module):
            raise RefusalError(
                "dynamic-access-possible",
                f"{name or 'The file'} uses the module as a value, so any code could list its names or set them.",
            )
    for use in program.here.reaches_own_globals:
        raise program.refusal(None, use, "it could list the names of the module")
    if any(access.lists_a_namespace for _, access in everywhere):
        for name, access in everywhere:
            for use in access.gets_modules_by_name:
                raise program.refusal(name, use, "it could get this module, and the program lists the names of an object")
    if any(access.may_change_any_module for _, access in everywhere):
        for name, access in everywhere:
            for use in access.sets_a_computed_name:
                raise program.refusal(name, use, "it could set the name of the new function")


def refuse_star_import(file: SourceFile) -> None:
    for node in file.tree.walk():
        if node.kind == "ImportFrom" and any(alias["name"] == "*" for alias in node["names"]):
            raise RefusalError(
                "star-import",
                "The file has `import *`, which could bind the name of the new function too.",
                file.start_of(node),
                "Import the names one by one.",
            )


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


def refuse_code_that_runs_at_exit(program: ProgramAccess, selected: Node) -> None:
    """When the interpreter exits, CPython 2.7 sets global variables to None, and that can still run code.

    Any Python file of the workspace can have that code, and call the selection through a method.
    Functions are followed by name, and special methods are taken to be called by anything.
    """
    file, workspace, python27 = program.file, program.workspace, program.python27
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
    for other, tree in workspace.other_trees(mentions, python27):
        if tree is not None:
            trees[other.name] = tree
        elif RUNS_AT_EXIT.search(other.text):
            raise _runs_at_exit(file, selected, f"{other.name}, which CPython 2.7 cannot compile to tell")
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


def _spelled_names(node: Node) -> list[str]:
    values = [node.fields.get(field) for field in FIELDS_WITH_NAMES]
    return [value for value in values if isinstance(value, str)]
