"""Whether code that calls `sys.exc_info` keeps the traceback away from code that could read its frames."""

from __future__ import annotations

from collections.abc import Collection, Iterator

from riktigrefactor_py2.syntax_tree import Node, owner_of, scope_of


def may_pass_the_traceback_on(exc_info: Node, reads_variables: Collection[str]) -> bool:
    """Of an expression that names `sys.exc_info`; the builtins in `reads_variables` can read a variable that has the traceback.

    Raising the traceback again does not count: every exception takes one to the callers.
    """
    call = exc_info.parent
    if call.kind != "Call" or call["func"] is not exc_info or exc_info["id" if exc_info.kind == "Name" else "attr"] != "exc_info":
        return True
    return _Traceback(reads_variables).leaves_from(call, is_whole_tuple=True)


def is_traceback_item(subscript: Node) -> bool:
    """Whether it is the last item of what `sys.exc_info()` returned, if its value is that."""
    return subscript.kind == "Subscript" and _constant_index(subscript) == "2"


class _Traceback:
    def __init__(self, reads_variables: Collection[str]):
        self._reads_variables = reads_variables
        self._followed: set[tuple[str, Node, bool]] = set()

    def leaves_from(self, value: Node, *, is_whole_tuple: bool) -> bool:
        """The value is what `sys.exc_info()` returned, or only the traceback."""
        parent = value.parent
        if parent.kind == "Expr":
            return False
        if parent.kind == "Assign":
            return any(self._leaves_from_target(target, is_whole_tuple) for target in parent["targets"])
        if not is_whole_tuple:
            return not (parent.kind == "Raise" and parent["tback"] is value)
        if parent.kind != "Subscript" or parent["value"] is not value or parent["ctx"] != "Load":
            return True
        if is_traceback_item(parent):
            return self.leaves_from(parent, is_whole_tuple=False)
        return _constant_index(parent) not in {"0", "1"} and not _is_slice_without_traceback(parent["slice"])

    def _leaves_from_target(self, target: Node, is_whole_tuple: bool) -> bool:
        if target.kind in {"Tuple", "List"} and is_whole_tuple and len(target["elts"]) == 3:
            return self._leaves_from_target(target["elts"][2], is_whole_tuple=False)
        if target.kind != "Name":
            return True
        owner = owner_of(target["variable"], scope_of(target))
        if owner is None or owner.kind != "FunctionDef":
            return True
        variable = target["variable"], owner, is_whole_tuple
        if variable in self._followed:
            return False
        self._followed.add(variable)
        return self._can_read_variables_by_name(owner) or any(
            self.leaves_from(read, is_whole_tuple=is_whole_tuple) for read in _reads_of(target["variable"], owner)
        )

    def _can_read_variables_by_name(self, function: Node) -> bool:
        return any(
            node.kind == "Exec" or (node.kind == "Name" and node["id"] in self._reads_variables) for node in function.walk()
        )


def _reads_of(variable: str, owner: Node) -> Iterator[Node]:
    for node in owner.walk():
        is_read = node.kind == "Name" and node["ctx"] == "Load" and node["variable"] == variable
        if is_read and owner_of(variable, scope_of(node)) is owner:
            yield node


def _constant_index(subscript: Node) -> str | None:
    index = subscript["slice"]
    return index["value"]["n"] if index.kind == "Index" and index["value"].kind == "Num" else None


def _is_slice_without_traceback(index: Node) -> bool:
    if index.kind != "Slice" or index["lower"] or index["step"] or not index["upper"]:
        return False
    return index["upper"].kind == "Num" and index["upper"]["n"] in {"1", "2"}
