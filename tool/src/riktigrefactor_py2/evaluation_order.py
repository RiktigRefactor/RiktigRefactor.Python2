"""What a statement evaluates before one of its expressions, and whether it evaluates that expression exactly once.

The Python 2.7 order differs from the text in places: a dict evaluates each value before its key,
and a call evaluates `*args` after the keyword arguments written behind it. The syntax tree has the order of a call.
"""

from __future__ import annotations

from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import EXPRESSION_KINDS, Node

PARTS_IN_ORDER = {
    "BinOp": ("left", "right"),
    "UnaryOp": ("operand",),
    "Call": ("func", "args", "keywords", "starargs", "kwargs"),
    "keyword": ("value",),
    "Attribute": ("value",),
    "Subscript": ("value", "slice"),
    "Index": ("value",),
    "Slice": ("lower", "upper", "step"),
    "ExtSlice": ("dims",),
    "Repr": ("value",),
    "List": ("elts",),
    "Tuple": ("elts",),
    "Set": ("elts",),
    "Yield": ("value",),
}
PARTS_OF_STATEMENTS_IN_ORDER = {
    "Expr": ("value",),
    "Return": ("value",),
    "Assign": ("value",),
    "AugAssign": ("target", "value"),
    "If": ("test",),
    "For": ("iter",),
    "With": ("context_expr",),
    "Raise": ("type", "inst", "tback"),
    "Print": ("dest", "values"),
}
PARTS_THAT_MAY_NOT_RUN_ONCE = {
    "BoolOp": "an operand of `and` or `or` after the first",
    "IfExp": "a branch of a conditional expression",
    "Compare": "a later operand of a chained comparison",
    "Lambda": "in a lambda",
    "arguments": "a default argument",
    "comprehension": "in a comprehension",
    "ListComp": "in a comprehension",
    "SetComp": "in a comprehension",
    "DictComp": "in a comprehension",
    "GeneratorExp": "in a comprehension",
    "While": "in the condition of a loop",
    "Assert": "in an `assert`, which `python -O` leaves out",
}


def evaluated_before(file: SourceFile, expression: Node) -> tuple[Node, list[Node]]:
    """The statement around the expression, and what it evaluates before the expression.

    A node whose parts the statement also uses before the expression, for example to print them, is in the list itself.
    """
    earlier: list[Node] = []
    child, parent = expression, expression.parent
    while parent.kind in EXPRESSION_KINDS | {"keyword", "Index", "Slice", "ExtSlice", "comprehension", "arguments"}:
        earlier += _parts_before(file, parent, child, PARTS_IN_ORDER)
        child, parent = parent, parent.parent
    return parent, earlier + _parts_before(file, parent, child, PARTS_OF_STATEMENTS_IN_ORDER)


def _parts_before(file: SourceFile, parent: Node, child: Node, parts_in_order: dict[str, tuple[str, ...]]) -> list[Node]:
    if parent.kind == "Dict":
        return _parts_of_dict_before(parent, child)
    if parent.kind == "Print" and any(child is value for value in parent["values"][1:]):
        return [parent]
    parts = _parts_evaluated_once(parent, parts_in_order)
    if any(part is child for part in parts):
        return _before(child, parts)
    if parent.kind in PARTS_THAT_MAY_NOT_RUN_ONCE:
        raise RefusalError(
            "evaluated-conditionally",
            f"The selection is {PARTS_THAT_MAY_NOT_RUN_ONCE[parent.kind]}, so it might not be evaluated exactly once.",
            file.start_of(child),
        )
    raise RefusalError(
        "statement-not-supported",
        f"The selection is in a part of `{parent.kind}` that is not supported.",
        file.start_of(child),
    )


def _parts_evaluated_once(parent: Node, parts_in_order: dict[str, tuple[str, ...]]) -> list[Node]:
    """In the order of evaluation."""
    if parent.kind == "BoolOp":
        return parent["values"][:1]
    if parent.kind == "IfExp":
        return [parent["test"]]
    if parent.kind == "Compare":
        return [parent["left"], parent["comparators"][0]]
    return [part for field in parts_in_order.get(parent.kind, ()) for part in _as_list(parent[field])]


def _parts_of_dict_before(dictionary: Node, child: Node) -> list[Node]:
    """Python 2.7 stores each item before it evaluates the next one, which calls `__hash__` and `__eq__` of the keys."""
    earlier: list[Node] = []
    for key, value in zip(dictionary["keys"], dictionary["values"], strict=True):
        if child is value:
            return earlier
        if child is key:
            return [*earlier, value]
        earlier += [value] if key.kind in {"Num", "Str"} else [dictionary]
    raise AssertionError("the expression is not in the dict")


def _as_list(part: Node | list[Node] | None) -> list[Node]:
    if part is None:
        return []
    return part if isinstance(part, list) else [part]


def _before(child: Node, parts: list[Node]) -> list[Node]:
    return parts[: next(index for index, part in enumerate(parts) if part is child)]
