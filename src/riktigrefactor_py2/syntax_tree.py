"""The syntax tree that CPython 2.7 reported, with parents and scopes."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

COMPREHENSION_SCOPES = {"GeneratorExp", "SetComp", "DictComp"}
FUNCTION_SCOPES = {"FunctionDef", "Lambda"} | COMPREHENSION_SCOPES
LOOPS = {"For", "While"}
EXPRESSION_KINDS = {
    "BoolOp", "BinOp", "UnaryOp", "Lambda", "IfExp", "Dict", "Set", "ListComp", "SetComp", "DictComp",
    "GeneratorExp", "Yield", "Compare", "Call", "Repr", "Num", "Str", "Attribute", "Subscript", "Name",
    "List", "Tuple",
}  # fmt: skip

STATEMENT_KINDS = {
    "FunctionDef", "ClassDef", "Return", "Delete", "Assign", "AugAssign", "Print", "For", "While", "If", "With", "Raise",
    "TryExcept", "TryFinally", "Assert", "Import", "ImportFrom", "Exec", "Global", "Expr", "Pass", "Break", "Continue",
}  # fmt: skip


class Node:
    """One node; `node["body"]` is a field. `names` is how each name is looked up, for a node that is a scope."""

    def __init__(self, report: dict[str, Any], parent: Node | None = None):
        self.kind: str = report["node"]
        self.parent = parent
        self.line: int | None = report.get("lineno")
        self.utf8_column: int = max(report.get("col_offset", 0), 0)
        self.names: dict[str, str] | None = report.get("scope")
        self.fields = {
            name: self._field(value)
            for name, value in sorted(report.items())
            if name not in {"node", "lineno", "col_offset", "scope"}
        }

    def _field(self, value: Any) -> Any:
        if isinstance(value, list):
            return [self._field(item) for item in value]
        if isinstance(value, dict) and "node" in value:
            return Node(value, self)
        if isinstance(value, dict):
            return value["constant"]
        return value

    def __getitem__(self, field: str) -> Any:
        return self.fields[field]

    def __repr__(self) -> str:
        return f"<{self.kind} at line {self.line}>"

    def children(self) -> Iterator[Node]:
        for value in self.fields.values():
            for item in value if isinstance(value, list) else [value]:
                if isinstance(item, Node):
                    yield item

    def walk(self) -> Iterator[Node]:
        waiting = [self]
        while waiting:
            node = waiting.pop()
            yield node
            waiting.extend(node.children())

    def ancestors(self) -> Iterator[Node]:
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def is_inside(self, others: list[Node]) -> bool:
        return any(self is other for other in others) or any(
            ancestor is other for ancestor in self.ancestors() for other in others
        )

    def with_position(self) -> Node:
        """The node itself, or the closest one around it that has a position."""
        return next(node for node in (self, *self.ancestors()) if node.line is not None or node.parent is None)


def _is_evaluated_outside(scope: Node, path_from_scope: list[Node]) -> bool:
    child = path_from_scope[0]
    grandchild = path_from_scope[1] if len(path_from_scope) > 1 else None
    if scope.kind == "ClassDef":
        return not any(child is statement for statement in scope["body"])
    if scope.kind == "FunctionDef" and any(child is decorator for decorator in scope["decorator_list"]):
        return True
    if child.kind == "arguments":
        return any(grandchild is default for default in child["defaults"])
    if scope.kind in COMPREHENSION_SCOPES:
        return child is scope["generators"][0] and grandchild is child["iter"]
    return False


def scope_of(node: Node) -> Node:
    """The scope whose code evaluates `node`; for a scope, the one around it."""
    path = [node]
    for ancestor in node.ancestors():
        if ancestor.names is not None and not _is_evaluated_outside(ancestor, path):
            return ancestor
        path.insert(0, ancestor)
    return node


def owner_of(variable: str, scope: Node) -> Node | None:
    """The function or class scope whose variable `variable` means in `scope`; None for a global or builtin."""
    while scope.names.get(variable) == "free":
        scope = scope_of(scope)
        while scope.kind == "ClassDef":
            scope = scope_of(scope)
    if scope.names.get(variable) == "local" and scope.kind != "Module":
        return scope
    return None


def names_bound_by(target: Node | None) -> set[str]:
    """The variables that an assignment to `target` binds."""
    if target is None:
        return set()
    if target.kind == "Name":
        return {target["variable"]}
    if target.kind in {"Tuple", "List"}:
        return set().union(*(names_bound_by(element) for element in target["elts"]))
    return set()


def parameters_of(function: Node) -> set[str]:
    arguments = function["args"]
    names = set().union(*(names_bound_by(argument) for argument in arguments["args"]))
    return names | {arguments[extra]["variable"] for extra in ("vararg", "kwarg") if arguments[extra]}


def is_same_code(one: Any, other: Any) -> bool:
    if isinstance(one, Node) and isinstance(other, Node):
        return (
            one.kind == other.kind
            and one.fields.keys() == other.fields.keys()
            and all(is_same_code(one[field], other[field]) for field in one.fields)
        )
    if isinstance(one, list) and isinstance(other, list):
        return len(one) == len(other) and all(map(is_same_code, one, other))
    return type(one) is type(other) and one == other
