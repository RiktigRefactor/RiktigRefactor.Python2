"""The syntax that means the same in a function called at once; everything else is refused."""

from __future__ import annotations

from collections.abc import Callable

from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import EXPRESSION_KINDS, LOOPS, Node

ALLOWED_EXPRESSIONS = {
    "BinOp", "UnaryOp", "BoolOp", "Compare", "IfExp",
    "Call", "keyword", "Attribute", "Subscript", "Index", "Slice", "ExtSlice", "Ellipsis",
    "Name", "Num", "Str", "Repr", "Dict", "Set", "List", "Tuple",
    "Lambda", "arguments", "vararg", "kwarg", "ListComp", "GeneratorExp", "SetComp", "DictComp", "comprehension",
}  # fmt: skip
ALLOWED_OPERATORS = {
    "Add", "Sub", "Mult", "Div", "Mod", "Pow", "LShift", "RShift", "BitOr", "BitXor", "BitAnd", "FloorDiv",
    "Invert", "Not", "UAdd", "USub", "And", "Or",
    "Eq", "NotEq", "Lt", "LtE", "Gt", "GtE", "Is", "IsNot", "In", "NotIn",
}  # fmt: skip
ALLOWED_STATEMENTS = {
    "Expr", "Assign", "AugAssign", "Print", "Pass", "Assert", "Raise", "Delete",
    "If", "For", "While", "With", "TryExcept", "TryFinally", "ExceptHandler", "Import", "ImportFrom", "alias",
}  # fmt: skip
SYNTAX_WITH_ITS_OWN_CODE = {
    "Return": (
        "return-in-selection",
        "The selection is not the end of its function, and `return` would leave only the new function.",
    ),
    "Yield": ("yield-in-selection", "`yield` would make the new function a generator."),
    "Break": ("break-in-selection", "`break` would leave a loop outside the new function."),
    "Continue": ("continue-in-selection", "`continue` would continue a loop outside the new function."),
    "Global": ("global-write", "A `global` declaration affects the whole function."),
    "Exec": ("exec-in-function", "`exec` can read or change local variables by name."),
}


def refuse_unsupported_syntax(file: SourceFile, selected: list[Node], also_allowed: frozenset[str] = frozenset()) -> None:
    allowed = ALLOWED_EXPRESSIONS | ALLOWED_OPERATORS | ALLOWED_STATEMENTS | also_allowed
    for root in selected:
        for node in root.walk():
            if node.kind in also_allowed:
                continue
            if node.kind in {"Break", "Continue"} and _loop_of(node).is_inside(selected):
                continue
            if node.kind in SYNTAX_WITH_ITS_OWN_CODE:
                code, message = SYNTAX_WITH_ITS_OWN_CODE[node.kind]
                raise RefusalError(code, message, file.start_of(node), "Select code without it.")
            if node.kind not in allowed:
                raise RefusalError(
                    "syntax-not-supported", f"The selection contains `{node.kind}`, which is not supported.", file.start_of(node)
                )
            if node.kind == "Name" and node["ctx"] == "Del":
                raise RefusalError("deletes-variable", f"The selection deletes `{node['id']}`.", file.start_of(node))


def _loop_of(jump: Node) -> Node:
    child = jump
    for node in jump.ancestors():
        if node.kind in LOOPS and any(child is statement for statement in node["body"]):
            return node
        child = node
    raise AssertionError("CPython compiles `break` and `continue` only in a loop")


CONSTANT_SYNTAX = {
    "Num", "Str", "Tuple", "BinOp", "UnaryOp", "BoolOp", "Compare", "IfExp", "Subscript", "Index", "Slice", "ExtSlice",
}  # fmt: skip


GIVES_ONE_OF_ITS_PARTS = {"BoolOp", "Compare", "IfExp"}
"""As `a or b`, or a comparison, which gives True or False: these make no new object."""


def is_constant(expression: Node) -> bool:
    """Whether CPython 2.7 may compute the expression when it compiles, and share the object."""
    return all(
        node["id"] in {"None", "__debug__"} if node.kind == "Name" else node.kind in CONSTANT_SYNTAX | ALLOWED_OPERATORS
        for node in expression.walk()
    )


def refuse_part_of_constant(file: SourceFile, expression: Node) -> None:
    for node in expression.ancestors():
        if node.kind in EXPRESSION_KINDS - GIVES_ONE_OF_ITS_PARTS and is_constant(node):
            raise RefusalError(
                "constant-expression",
                "The selection is part of a constant, which CPython may compute once and share.",
                file.start_of(node),
                "Select the whole constant.",
            )


def refuse_changed_truth_tests(file: SourceFile, expression: Node) -> None:
    """In `if a and b:`, CPython tests `a` once; a function that returns `a and b` tests `a`, and then `if` tests it again."""
    if not _some_operand(expression, _is_short_circuit):
        return
    condition, parent = expression, expression.parent
    while parent.kind == "IfExp" and condition is not parent["test"]:
        condition, parent = parent, parent.parent
    is_tested = (
        parent.kind in {"BoolOp", "comprehension"}
        or (parent.kind == "UnaryOp" and parent["op"].kind == "Not")
        or ("test" in parent.fields and parent["test"] is condition)
    )
    if is_tested:
        raise RefusalError(
            "truth-test-count-changes",
            "Python would test an operand of the selected condition for truth twice instead of once.",
            file.start_of(expression),
            "Select one operand, or the whole statement.",
        )


def _is_short_circuit(node: Node) -> bool:
    return node.kind == "BoolOp" or (node.kind == "Compare" and len(node["ops"]) > 1)


def _some_operand(node: Node, matches: Callable[[Node], bool]) -> bool:
    if node.kind == "UnaryOp":
        return _some_operand(node["operand"], matches)
    if node.kind == "IfExp":
        return _some_operand(node["body"], matches) or _some_operand(node["orelse"], matches)
    return matches(node)
