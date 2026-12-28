"""Which variables of a function are certainly assigned at a place in it.

A variable that is deleted anywhere in the function never counts as assigned.
So assignments only add variables, and one pass is enough for loops and exceptions.
"""

from __future__ import annotations

from riktigrefactor_py2.syntax_tree import (
    COMPREHENSION_SCOPES,
    LOOPS,
    Node,
    names_bound_by,
    parameters_of,
    scope_of,
)

Assigned = frozenset
NOTHING: Assigned[str] = Assigned()
MAY_LEAVE_EARLY = LOOPS | {"TryExcept", "TryFinally", "With"}


def names_assigned_before(node: Node, scope: Node) -> Assigned[str]:
    """The variables of `scope` that are assigned whenever `scope` evaluates `node`."""
    if scope.kind in COMPREHENSION_SCOPES:
        return AssignmentStates({}).at(node, scope)
    states = AssignmentStates({})
    if scope.kind == "FunctionDef":
        states.after_block(scope["body"], Assigned(parameters_of(scope)))
    else:
        states.before[id(scope["body"])] = Assigned(parameters_of(scope))
    return states.at(node, scope) - names_deleted_in(scope["body"], scope)


def names_deleted_in(statements: list[Node] | Node, scope: Node) -> set[str]:
    roots = statements if isinstance(statements, list) else [statements]
    return {
        node["variable"]
        for root in roots
        for node in root.walk()
        if node.kind == "Name" and node["ctx"] == "Del" and scope_of(node) is scope
    }


def names_read_after(statements: list[Node], variables: set[str], reads: list[Node], scope: Node) -> set[str]:
    """Which of `variables` a later read among `reads` can find as `statements` left them."""
    states = AssignmentStates({}, forgotten_at=statements, forgotten=Assigned(variables))
    states.after_block(scope["body"], Assigned(variables))
    deleted = names_deleted_in(scope["body"], scope)
    return {read["variable"] for read in reads if read["variable"] not in states.at(read, scope) - deleted}


class AssignmentStates:
    """`before` has the variables assigned before each statement; `None` instead of a set means "not reachable".

    When `forgotten_at` is given, those statements make the variables `forgotten` unassigned.
    """

    def __init__(
        self,
        before: dict[int, Assigned[str]],
        forgotten_at: list[Node] | None = None,
        forgotten: Assigned[str] = NOTHING,
    ):
        self.before = before
        self.forgotten = forgotten
        self._forgotten_after = forgotten_at[-1] if forgotten_at else None
        self._around_forgotten = {id(node) for node in forgotten_at[0].ancestors()} if forgotten_at else set()
        self._states_at_break: list[list[Assigned[str]]] = []

    def at(self, node: Node, scope: Node) -> Assigned[str]:
        """The state of the closest statement around `node`, plus the comprehension targets assigned within it."""
        added: set[str] = set()
        child, grandchild = node, None
        while id(child) not in self.before and child is not scope:
            parent = child.parent
            if parent.kind in COMPREHENSION_SCOPES | {"ListComp"}:
                added |= _targets_assigned_before(parent, child, grandchild)
            child, grandchild = parent, child
        return self.before.get(id(child), Assigned()) | added

    def after_block(self, statements: list[Node], state: Assigned[str] | None) -> Assigned[str] | None:
        for statement in statements:
            if state is None:
                return None
            if id(statement) in self._around_forgotten and statement.kind in MAY_LEAVE_EARLY:
                state -= self.forgotten
            self.before[id(statement)] = state
            state = self._after(statement, state)
            if statement is self._forgotten_after and state is not None:
                state -= self.forgotten
        return state

    def _after(self, statement: Node, state: Assigned[str]) -> Assigned[str] | None:
        kind = statement.kind
        if kind == "Assign":
            return state.union(*(names_bound_by(target) for target in statement["targets"]))
        if kind == "AugAssign":
            return state | names_bound_by(statement["target"])
        if kind in {"FunctionDef", "ClassDef"}:
            return state | {statement["variable"]}
        if kind in {"Import", "ImportFrom"}:
            return state | {alias["variable"] for alias in statement["names"] if "variable" in alias.fields}
        if kind in {"Return", "Raise", "Continue"}:
            return None
        if kind == "Break":
            self._states_at_break[-1].append(state)
            return None
        if kind == "If":
            return _either(self.after_block(statement["body"], state), self.after_block(statement["orelse"], state))
        if kind in LOOPS:
            return self._after_loop(statement, state)
        if kind == "With":
            self.after_block(statement["body"], state | names_bound_by(statement["optional_vars"]))
            return state
        if kind == "TryExcept":
            after = self.after_block(statement["orelse"], self.after_block(statement["body"], state))
            for handler in statement["handlers"]:
                after = _either(after, self.after_block(handler["body"], state | names_bound_by(handler["name"])))
            return after
        if kind == "TryFinally":
            after_body = self.after_block(statement["body"], state)
            after_finally = self.after_block(statement["finalbody"], state)
            if after_body is None or after_finally is None:
                return None
            return after_body | after_finally
        return state

    def _after_loop(self, loop: Node, state: Assigned[str]) -> Assigned[str] | None:
        target = loop["target"] if loop.kind == "For" else None
        self._states_at_break.append([])
        self.after_block(loop["body"], state | names_bound_by(target))
        breaks = self._states_at_break.pop()
        after = self.after_block(loop["orelse"], state)
        for state_at_break in breaks:
            after = _either(after, state_at_break)
        return after


def list_comprehension_that_assigned(variable: str, node: Node, scope: Node) -> Node | None:
    """The innermost list comprehension of `scope` around `node` that assigns the variable before it evaluates `node`."""
    child, grandchild = node, None
    for ancestor in node.ancestors():
        if ancestor is scope:
            return None
        if ancestor.kind == "ListComp" and variable in _targets_assigned_before(ancestor, child, grandchild):
            return ancestor
        child, grandchild = ancestor, child
    return None


def _either(one: Assigned[str] | None, other: Assigned[str] | None) -> Assigned[str] | None:
    if one is None or other is None:
        return one if other is None else other
    return one & other


def _targets_assigned_before(comprehension: Node, child: Node, grandchild: Node | None) -> set[str]:
    assigned: set[str] = set()
    for generator in comprehension["generators"]:
        if child is generator and grandchild is generator["iter"]:
            break
        if child is generator and grandchild is generator["target"]:
            break
        assigned |= names_bound_by(generator["target"])
        if child is generator:
            break
    return assigned
