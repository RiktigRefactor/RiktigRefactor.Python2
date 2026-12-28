"""Every use of a variable in a tree, and the scope that owns the variable."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from riktigrefactor_py2.assignment import names_assigned_before
from riktigrefactor_py2.syntax_tree import COMPREHENSION_SCOPES, LOOPS, Node, owner_of, scope_of


@dataclass(frozen=True, eq=False)
class Use:
    node: Node
    variable: str
    """The name as CPython uses it: a private name is mangled."""
    scope: Node
    owner: Node | None
    """None for a global or a builtin."""
    reads: bool
    """Also true for `del`, which fails when the variable is not assigned."""
    binds: bool

    @property
    def runs_later(self) -> bool:
        """Whether a function or generator expression between the owner and the use may run it at another time."""
        return self.owner is not None and runs_later(self.scope, self.owner)


class Variables:
    def __init__(self, tree: Node):
        self.uses = [use for node in tree.walk() for use in _uses_at(node)]
        self._by_owner: dict[tuple[Node, str], list[Use]] = defaultdict(list)
        for use in self.uses:
            if use.owner is not None:
                self._by_owner[use.owner, use.variable].append(use)

    def uses_of(self, owner: Node, variable: str) -> list[Use]:
        return self._by_owner[owner, variable]

    def uses_inside(self, nodes: list[Node]) -> list[Use]:
        """In source order."""
        inside = {id(node) for selected in nodes for node in selected.walk()}
        uses = [use for use in self.uses if id(use.node) in inside]
        return sorted(uses, key=lambda use: _source_position(use.node))

    def never_changes_after(self, owner: Node, variable: str, reader: Node) -> bool:
        """Whether `variable` has its one and only value when code in `reader`, a scope inside `owner`, is created."""
        bindings = [use for use in self.uses_of(owner, variable) if use.binds or _is_delete(use.node)]
        if len(bindings) != 1 or _is_repeated(bindings[0].node, owner):
            return False
        while scope_of(reader) is not owner:
            reader = scope_of(reader)
        return variable in names_assigned_before(reader, owner)


def runs_later(scope: Node, owner: Node) -> bool:
    """A set or dict comprehension, and a class body, run where they are written, and never again."""
    while scope is not owner:
        if scope.kind not in {"SetComp", "DictComp", "ClassDef"}:
            return True
        scope = scope_of(scope)
    return False


def _source_position(node: Node) -> tuple[int, int]:
    positioned = node.with_position()
    return positioned.line or 0, positioned.utf8_column


def _is_delete(node: Node) -> bool:
    return node.kind == "Name" and node["ctx"] == "Del"


def _is_repeated(node: Node, owner: Node) -> bool:
    if owner.kind in COMPREHENSION_SCOPES:
        return True
    return is_in_loop(node, owner)


def is_in_loop(node: Node, scope: Node) -> bool:
    for ancestor in node.ancestors():
        if ancestor is scope:
            return False
        if ancestor.kind in LOOPS | {"ListComp"}:
            return True
    return False


def _uses_at(node: Node) -> Iterable[Use]:
    if node.kind in {"FunctionDef", "ClassDef", "alias", "vararg", "kwarg"}:
        if "variable" in node.fields:
            yield _use(node, node["variable"], reads=False, binds=True)
    elif node.kind == "Name":
        is_augmented = node.parent.kind == "AugAssign" and node.parent["target"] is node
        yield _use(
            node,
            node["variable"],
            reads=node["ctx"] in {"Load", "Del"} or is_augmented,
            binds=node["ctx"] in {"Store", "Param"},
        )


def _use(node: Node, variable: str, *, reads: bool, binds: bool) -> Use:
    scope = scope_of(node)
    return Use(node, variable, scope, owner_of(variable, scope), reads, binds)
