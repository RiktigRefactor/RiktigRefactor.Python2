"""Follows calls by name, through the files of the workspace.

As in RiktigRefactor.Python, a function that is reached as an attribute of an object is not followed, which is a limitation.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator

from riktigrefactor_py2.dynamic_access import ImportedNames, may_be_the_same_module
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.syntax_tree import Node, owner_of, scope_of
from riktigrefactor_py2.workspace import Workspace

DEFINITIONS = {"FunctionDef", "ClassDef"}


class ReachedCode:
    def __init__(self, tree: Node, workspace: Workspace, python27: Python27):
        self._tree = tree
        self._workspace = workspace
        self._python27 = python27

    def any_file_mentions(self, word: str, text: str) -> bool:
        """The text is that of the edited file."""
        return word in text or any(word in file.text for file in self._workspace.other_python_files())

    def reached_from(self, roots: Iterable[Node], *, follows_self: bool = False) -> Iterator[Node]:
        """The roots, and each function or class that they name, directly or through others.

        `follows_self` also follows `self.name` to a method that the same class defines.
        """
        waiting = list(roots)
        reached = {id(node) for node in waiting}
        while waiting:
            code = waiting.pop()
            yield code
            for definition in self._definitions_named_in(code, follows_self):
                if id(definition) not in reached:
                    reached.add(id(definition))
                    waiting.append(definition)

    def _definitions_named_in(self, code: Node, follows_self: bool) -> Iterator[Node]:
        tree = _tree_of(code)
        imports = self._imports_of(tree)
        for node in code.walk():
            if node.kind not in {"Name", "Attribute"} or node["ctx"] != "Load":
                continue
            path = imports.path_of(node)
            if path is not None:
                yield from self._definitions_in_other_files(path)
            elif node.kind == "Name":
                owner = owner_of(node["variable"], scope_of(node))
                yield from self._definitions_in(tree).get((node["variable"], owner), [])
            elif follows_self:
                yield from _method_of_the_same_class(node)

    def imports_around(self, code: Node) -> ImportedNames:
        return self._imports_of(_tree_of(code))

    def _imports_of(self, tree: Node) -> ImportedNames:
        return self._workspace.once(("imports", tree), lambda: ImportedNames(tree))

    def _definitions_in(self, tree: Node) -> dict[tuple[str, Node | None], list[Node]]:
        def find() -> dict[tuple[str, Node | None], list[Node]]:
            found: dict[tuple[str, Node | None], list[Node]] = {}
            for node in tree.walk():
                if node.kind in DEFINITIONS:
                    found.setdefault((node["variable"], _owner_of_definition(node)), []).append(node)
            return found

        return self._workspace.once(("definitions", tree), find)

    def _definitions_in_other_files(self, path: str, already: frozenset[str] = frozenset()) -> Iterator[Node]:
        """A file that imports the name itself, as a package does, passes it on."""
        module, _, name = path.rpartition(".")
        if not module or path in already:
            return
        parts = tuple(module.split("."))
        files = [
            file
            for file in self._workspace.other_python_files()
            if may_be_the_same_module(file.module, parts) and re.search(rf"\b{re.escape(name)}\b", file.text)
        ]
        trees = [tree for _, tree in self._workspace.trees_of(files, self._python27) if tree is not None]
        if may_be_the_same_module(self._workspace.edited_module, parts):
            trees.append(self._tree)
        for tree in trees:
            yield from self._definitions_in(tree).get((name, None), [])
            passed_on = self._imports_of(tree).path_of_global(name)
            if passed_on is not None:
                yield from self._definitions_in_other_files(passed_on, already | {path})


def _tree_of(code: Node) -> Node:
    *_, tree = (code, *code.ancestors())
    return tree


def _owner_of_definition(definition: Node) -> Node | None:
    scope = scope_of(definition)
    return owner_of(definition["variable"], scope)


def _method_of_the_same_class(attribute: Node) -> Iterator[Node]:
    if attribute["value"].kind != "Name":
        return
    for method in attribute.ancestors():
        around = method.parent
        if method.kind == "FunctionDef" and around is not None and around.kind == "ClassDef":
            arguments = method["args"]["args"]
            if arguments and arguments[0].kind == "Name" and arguments[0]["id"] == attribute["value"]["id"]:
                yield from (node for node in around["body"] if node.kind == "FunctionDef" and node["id"] == attribute["attr"])
            return
