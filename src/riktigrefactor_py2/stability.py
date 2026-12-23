"""Which expressions are stable: evaluating one has no effect, cannot raise, and gives the same value whatever runs around it."""

from __future__ import annotations

import re
from functools import cache

from riktigrefactor_py2.assignment import names_assigned_before
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.new_name import BUILTINS_OF_PYTHON_27, Workspace, files_of, is_python
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import Node, scope_of
from riktigrefactor_py2.variables import Use, Variables

BUILTINS_THAT_SITE_ADDS = {"copyright", "credits", "exit", "help", "license", "quit"}
ALWAYS_BUILTIN = set(BUILTINS_OF_PYTHON_27.split()) - BUILTINS_THAT_SITE_ADDS
SETS_ATTRIBUTE_BY_NAME = {"setattr", "delattr"}
CAN_REBIND_ANY_GLOBAL = SETS_ATTRIBUTE_BY_NAME | {
    "__setattr__", "__delattr__", "__dict__", "__builtins__", "globals", "locals", "vars", "exec", "execfile", "eval",
    "reload", "load_source", "load_module", "load_compiled", "load_dynamic",
    "f_globals", "func_globals", "__globals__",
}  # fmt: skip


class Stability:
    """For the expressions that one statement evaluates, up to and including the selection."""

    def __init__(
        self,
        file: SourceFile,
        variables: Variables,
        statement: Node,
        evaluated: list[Node],
        workspace: Workspace,
        python27: Python27,
    ):
        self._file = file
        self._variables = variables
        self._function = scope_of(statement)
        self._assigned = names_assigned_before(statement, self._function)
        self._assigned_meanwhile = {
            use.variable
            for use in variables.uses_inside(evaluated)
            if use.binds and not use.reads and use.scope is self._function
        }
        self._workspace = workspace
        self._python27 = python27
        self._use_of = {id(use.node): use for use in variables.uses}
        self._is_stable_global = cache(self._is_stable_global_variable)

    def is_stable(self, node: Node) -> bool:
        if node.kind in {"Num", "Str"}:
            return True
        if node.kind in {"Tuple", "List"}:
            return all(map(self.is_stable, node["elts"]))
        if node.kind == "Lambda":
            return not node["args"]["defaults"]
        return node.kind == "Name" and (node["id"] in {"None", "__debug__"} or self._is_stable_variable(self._use_of[id(node)]))

    def _is_stable_variable(self, use: Use) -> bool:
        if use.owner is None:
            return self._is_stable_global(use.variable)
        if use.owner is self._function:
            return use.variable in self._assigned and use.variable not in self._assigned_meanwhile
        return self._variables.never_changes_after(use.owner, use.variable, self._function)

    def _is_stable_global_variable(self, name: str) -> bool:
        if self._workspace.edited_file.stem == "__init__":
            return False  # Importing a submodule assigns a global variable of its package.
        changes = [use for use in self._variables.uses if use.owner is None and use.variable == name and _changes(use)]
        if changes:
            is_defined = len(changes) == 1 and self._is_defined_before_function(changes[0].node)
        else:
            is_defined = name in ALWAYS_BUILTIN
        return is_defined and not _can_rebind(self._file.tree, name) and not self._is_rebound_in_another_file(name)

    def _is_defined_before_function(self, binding: Node) -> bool:
        statement = binding
        if binding.kind == "alias" or (binding.kind == "Name" and binding.parent.kind == "Assign"):
            statement = binding.parent
        around = next(node for node in (self._function, *self._function.ancestors()) if node.parent is self._file.tree)
        statements = self._file.tree["body"]
        before = statements[: next(index for index, other in enumerate(statements) if other is around)]
        if statement is around:
            return around.kind == "FunctionDef" and not around["decorator_list"]
        kinds = {"FunctionDef", "ClassDef", "Import", "ImportFrom", "Assign"}
        return statement.kind in kinds and any(statement is other for other in before)

    def _is_rebound_in_another_file(self, name: str) -> bool:
        words = "|".join(sorted(CAN_REBIND_ANY_GLOBAL | {re.escape(name)}))
        may_rebind = re.compile(rf"(?<![A-Za-z0-9_])(?:{words})(?![A-Za-z0-9_])")
        suspects = []
        for path in files_of(self._workspace.root):
            if path != self._workspace.edited_file:
                data = path.read_bytes()
                text = data.decode("latin-1")
                if is_python(path, text) and may_rebind.search(text):
                    suspects.append(data)
        reports = self._python27.reports_on(suspects) if suspects else []
        return any("error" in report or _can_rebind(Node(report["tree"]), name) for report in reports)


def _changes(use: Use) -> bool:
    return use.binds or (use.node.kind == "Name" and use.node["ctx"] == "Del")


def _can_rebind(tree: Node, name: str) -> bool:
    """Whether the code may assign the global variable `name` of another module, or of its own by a computed name."""
    return any(_is_rebinding(node, name) for node in tree.walk())


def _is_rebinding(node: Node, name: str) -> bool:
    if node.kind == "Exec":
        return True
    if node.kind == "Attribute":
        return (node["attr"] == name and node["ctx"] != "Load") or node["attr"] in CAN_REBIND_ANY_GLOBAL
    if node.kind == "Name" and node["id"] in SETS_ATTRIBUTE_BY_NAME:
        return not _names_its_attribute(node)
    if node.kind == "Name":
        return node["id"] in CAN_REBIND_ANY_GLOBAL
    if node.kind == "alias":
        return node["name"] in CAN_REBIND_ANY_GLOBAL
    if node.kind == "keyword":
        return _content(node["arg"]) == name
    return node.kind == "Str" and re.search(rf"(?:^|[.:]){re.escape(name)}$", _content(node["s"])) is not None


def _names_its_attribute(function: Node) -> bool:
    """As in `setattr(module, "name", value)`; the string is checked by itself."""
    call = function.parent
    return call.kind == "Call" and call["func"] is function and len(call["args"]) > 1 and call["args"][1].kind == "Str"


def _content(literal: str) -> str:
    return literal.lstrip("bu")[1:-1]
