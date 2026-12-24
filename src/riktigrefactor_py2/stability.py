"""Which expressions are stable: evaluating one has no effect, cannot raise, and gives the same value whatever runs around it."""

from __future__ import annotations

from functools import cache

from riktigrefactor_py2.assignment import names_assigned_before
from riktigrefactor_py2.new_name import BUILTINS_OF_PYTHON_27, names_of_submodules
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import Node, scope_of
from riktigrefactor_py2.unsafe_code import ProgramAccess
from riktigrefactor_py2.variables import Use, Variables

BUILTINS_THAT_SITE_ADDS = {"copyright", "credits", "exit", "help", "license", "quit"}
ALWAYS_BUILTIN = set(BUILTINS_OF_PYTHON_27.split()) - BUILTINS_THAT_SITE_ADDS


class Stability:
    """For the expressions that one statement evaluates, up to and including the selection."""

    def __init__(
        self,
        file: SourceFile,
        variables: Variables,
        statement: Node,
        evaluated: list[Node],
        program: ProgramAccess,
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
        self._program = program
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
        if self._has_star_import() or self._may_be_rebound(name):
            return False
        changes = [use for use in self._variables.uses if use.owner is None and use.variable == name and _changes(use)]
        if changes:
            return len(changes) == 1 and self._is_defined_before_function(changes[0].node)
        return name in ALWAYS_BUILTIN and not self._may_be_set_on_any_object(name)

    def _may_be_rebound(self, name: str) -> bool:
        """Whether other code may assign the global variable of this module, as RiktigRefactor.Python decides it."""
        module = self._program.workspace.edited_module
        return (
            bool(self._program.here.reaches_own_globals)
            or name in names_of_submodules(self._program.workspace)
            or any(
                access.may_change_any_module or access.uses_as_value(module) or access.sets_on(module, name)
                for _, access in self._program.everywhere()
            )
        )

    def _may_be_set_on_any_object(self, name: str) -> bool:
        return any(access.calls_setattr or name in access.set_on_anything for _, access in self._program.everywhere())

    def _has_star_import(self) -> bool:
        return any(node.kind == "alias" and node["name"] == "*" for node in self._file.tree.walk())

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


def _changes(use: Use) -> bool:
    return use.binds or (use.node.kind == "Name" and use.node["ctx"] == "Del")
