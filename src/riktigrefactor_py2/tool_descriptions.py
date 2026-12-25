"""What the MCP server says about each refactoring; it is often the only documentation that an agent reads."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolDescription:
    does: str
    use_when: str
    location: str
    """What the location must cover."""
    needs: str
    common_refusals: tuple[str, ...]
    new_name: str | None = None
    """What the required option `newName` names, for a refactoring that has it."""


TOOL_DESCRIPTIONS = {
    "extract-iife": ToolDescription(
        "Extract Non-capturing Lambda / IIFE: wraps an expression in a lambda, or whole statements in a nested function, that "
        "captures nothing and is called at once.",
        "You want to see what a block reads and writes before you decide where it belongs.",
        "A range in a function: a whole expression, or whole statements.",
        "Control flow stays inside the selection, and what it reads and writes can be passed and returned.",
        ("possibly-unbound-variable", "return-in-selection", "closure-captures-variable", "writes-lost-on-exception"),
    ),
    "extract-method": ToolDescription(
        "Extract Method: moves an expression or whole statements of a function into a new function of the module, and calls it.",
        "A part of a function does one thing that you can name.",
        "A range in a function: a whole expression, or whole statements.",
        "Control flow stays inside the selection, nothing in the workspace uses the new name, and the code around it does not "
        "look up names dynamically.",
        ("function-name-taken", "possibly-unbound-variable", "return-in-selection", "dynamic-access-possible"),
        "the new function",
    ),
    "extract-variable": ToolDescription(
        "Extract Variable: assigns an expression to a new local variable just before its statement, and uses the variable.",
        "An expression takes thought to read, and a name would say what it is.",
        "A range in a function: a whole expression. Only this occurrence is replaced.",
        "The expression is evaluated exactly once, and evaluating it before the rest of its statement cannot be observed.",
        ("evaluation-order-changes", "evaluated-conditionally", "statement-not-supported", "variable-name-taken"),
        "the new variable",
    ),
}

SELECTION_PATTERN = (
    "It is important to specify accurately the thing to be refactored: serious mistakes have been made by getting this wrong. "
    "A wrong location can still succeed, preserving behavior while changing the wrong code. "
    "Line and column numbers are easy to get wrong. "
    "In `selectionPattern`, give a regex for the code you intend to change: the whole identifier or keyword for a cursor, or the "
    "whole selection for a range. "
    "Write it from what you mean to change, not by reading back what is at your line and column, or it checks nothing. "
    "To say which occurrence you mean, include the surrounding code and put a group around the target, as in "
    "`var (count) = 0;`. "
    "Prefer to leave out the line and column: with a group around the target, the tool finds it, and refuses unless the regex "
    "matches exactly one place in the file. "
    "If you do give the line and column, they point at the target, not at the surrounding code. "
    "Use only one capturing group; write any others as `(?:...)`. "
    "Escape regex characters such as `(`, `.` and `[`. "
    "If the call is refused for a mismatch, correct the line and column or leave them out; do not loosen the regex to something "
    "like `.*`. "
    "The regex is one of Python 3's `re` module, where `.` also matches line breaks, and `^` and `$` match at each line."
)

INSTRUCTIONS = """\
riktig-py2 refactors Python 2.7 code and preserves its behavior, or refuses.

When: for every change that one of these tools covers, use the tool instead of editing by hand, also when the edit looks \
easy and the code has no tests. Refactor for a reason, in small steps, and only as far as the task needs. For Python 3 code, \
use riktig-py instead.

Locations: give `file` and a `selectionPattern` whose one group is the target, and leave out the line and column.

Refusals: a refusal is a fact about the code. Do what its suggestion says, often another selection or a refactoring to do \
first; `explain_refusal` says more. Never make the same change by hand without telling the user that nothing has checked it.

Experimental: every refactoring here is experimental. Ask the user before you give `experimental`, and review the result. \
Read the warnings.

Commits: commit each refactoring on its own, apart from behavior changes, with the message of the result's `commit`.
"""
