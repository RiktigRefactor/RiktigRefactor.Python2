"""Refuses code that would behave differently in a function of the module, which is found through a global variable."""

from __future__ import annotations

import re
from collections.abc import Iterator

from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import Node, scope_of
from riktigrefactor_py2.unsafe_code import ProgramAccess

MAKES_WEAK_REFERENCE = {"ref", "proxy"}
RUNS_AT_EXIT = re.compile(r"\b(?:__del__|weakref|yield)\b")
CATCHES_GENERATOR_EXIT = {"BaseException", "GeneratorExit"}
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
    """When the interpreter exits, CPython 2.7 sets global variables to None, and can still run code afterwards.

    That code is `__del__`, a callback of a weak reference, and what a suspended generator does when it is closed.
    What it calls is followed by name, and by `self.name` within a class.
    """
    around = {selected, *selected.ancestors()}
    trees = [("this file", program.file.tree)]
    for file, tree in program.workspace.other_trees(RUNS_AT_EXIT, program.python27):
        if tree is not None:
            trees.append((file.name, tree))
    for name, tree in trees:
        for what, code in _code_that_runs_at_exit(tree):
            if any(reached in around for reached in program.reached_code.reached_from([code], follows_self=True)):
                raise RefusalError(
                    "may-run-at-interpreter-exit",
                    f"The selection may run from {what} in {name} when the interpreter exits, "
                    "and the new function may be gone by then.",
                    program.file.start_of(selected),
                    "Use Extract Non-capturing Lambda / IIFE.",
                )


def _code_that_runs_at_exit(tree: Node) -> Iterator[tuple[str, Node]]:
    for node in tree.walk():
        if node.kind == "FunctionDef" and node["id"] == "__del__":
            yield "`__del__`", node
        elif node.kind == "Assign" and any("__del__" in _spelled_names(target) for target in node["targets"]):
            yield "`__del__`", node["value"]
        elif node.kind == "Call" and len(node["args"]) > 1 and MAKES_WEAK_REFERENCE & set(_spelled_names(node["func"])):
            yield "a callback of a weak reference", node["args"][1]
        elif node.kind == "Yield":
            for code in _code_that_runs_when_closed(node):
                yield "a suspended generator", code


def _code_that_runs_when_closed(place: Node) -> Iterator[Node]:
    """What the generator still runs when it is closed at this `yield`."""
    generator = scope_of(place)
    child = place
    for node in place.ancestors():
        if node is generator:
            return
        is_in_body = child in node["body"] if node.kind in {"TryFinally", "TryExcept"} else False
        if node.kind == "TryFinally" and is_in_body:
            yield from node["finalbody"]
        if node.kind == "TryExcept" and is_in_body:
            for handler in node["handlers"]:
                if handler["type"] is None or CATCHES_GENERATOR_EXIT & set(_spelled_names(handler["type"])):
                    yield from handler["body"]
        child = node


def _spelled_names(node: Node) -> list[str]:
    values = [node.fields.get(field) for field in FIELDS_WITH_NAMES]
    return [value for value in values if isinstance(value, str)]
