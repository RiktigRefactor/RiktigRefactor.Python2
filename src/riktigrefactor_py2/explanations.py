"""What each refusal code means and what to do about it, for `explain-refusal` and docs/refusal-codes.md."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Explanation:
    meaning: str
    """What the tool found, and why going on could change behavior."""
    next_steps: tuple[str, ...]
    """Most useful first."""
    example: str | None = None


EXPLANATIONS: dict[str, Explanation] = {
    "break-in-selection": Explanation(
        "The selection contains a `break` of a loop around it, and a new function cannot leave a loop of its caller.",
        ("Select the whole loop.", "Select less, so that the `break` is outside the selection."),
    ),
    "closure-captures-variable": Explanation(
        "An inner function or generator expression shares a variable that may be assigned at another time. "
        "The new function would have a copy, so one of them could see an old value.",
        (
            "Select all the code that uses the variable, with the inner function.",
            "Select less, so that the variable or the inner function is outside the selection.",
        ),
    ),
    "constant-expression": Explanation(
        "The selection is part of a constant, which CPython 2.7 computes once and shares. "
        "Apart from it, the constant would be a new object each time.",
        ("Select the whole constant.",),
        "return (1000, 2)  # refused when only `1000` is selected; select `(1000, 2)`\n",
    ),
    "continue-in-selection": Explanation(
        "The selection contains a `continue` of a loop around it, and a new function cannot continue a loop of its caller.",
        ("Select the whole loop.", "Select less, so that the `continue` is outside the selection."),
    ),
    "declaration-escapes": Explanation(
        "Only the selection assigns a variable that the rest of the function uses, and the call would not assign it, "
        "so the rest would read a global variable.",
        ("Select the other uses of the variable too.", "Select less, so that the assignment is outside the selection."),
    ),
    "deletes-variable": Explanation(
        "The selection deletes a variable. In a new function that would leave the variable of the caller assigned.",
        ("Select less, so that the `del` is outside the selection.",),
    ),
    "docstring-in-selection": Explanation(
        "The selection has a docstring, or for Extract Method starts with a string that would become one. "
        "A program can read docstrings.",
        ("Leave the string out of the selection.",),
    ),
    "dynamic-access-possible": Explanation(
        "The function around the selection, or code that it names, could find or list the names of the module, for example "
        "with `eval`, `globals()`, or `sys.modules`; or the selection uses `globals`. Such code could see the new function.",
        (
            "For Extract Method, use Extract Non-capturing Lambda / IIFE or Extract Variable, which add no name to the module.",
            "If the selection uses `globals`, leave that out of it.",
        ),
    ),
    "eval-in-function": Explanation(
        "The selection, or the function around selected statements, uses `eval` or `input`, or a Python file of the workspace "
        "uses one as a value. The code that these run can read any variable by its name, and a new function has other ones.",
        (
            "Select an expression that does not use them; the rest of the function may.",
            "When the message names another file, look there for `eval` or `input` that is not called at once.",
        ),
    ),
    "evaluated-conditionally": Explanation(
        "The selection might not be evaluated exactly once each time its statement runs, as after `and` or in a loop's "
        "condition. The new variable would always be evaluated once.",
        (
            "Use Extract Method, or Extract Non-capturing Lambda / IIFE, which leave the evaluation where it is.",
            "Select the whole expression that evaluates it conditionally, unless that is itself a condition.",
        ),
        "if shop and shop.price():  # refused for `shop.price()`: it must not run without a shop\n    sell()\n",
    ),
    "evaluation-order-changes": Explanation(
        "The statement evaluates something before the selection, and swapping them may show, because one of them can run code "
        "that affects the other.",
        (
            "Select an expression that includes what is evaluated first.",
            "Extract what is evaluated first into a variable of its own, and then this.",
            "Use Extract Method, or Extract Non-capturing Lambda / IIFE, which keep the order.",
        ),
        "return load() + save()  # refused for `save()`; extract `load()` first\n",
    ),
    "exception-state-visible": Explanation(
        "The rest of the function, or a function that it names, reads the current exception, and could see one that the "
        "selection handled. CPython 2.7 forgets a handled exception when the function that handled it returns.",
        (
            "Select up to the end of the function.",
            "Select less, so that the `try` or `with` is outside the selection.",
        ),
    ),
    "exec-in-function": Explanation(
        "The function uses `exec`, the selection or the function around selected statements uses `execfile`, or a Python file "
        "of the workspace uses `execfile` as a value. The code that these run can read or assign any variable by its name.",
        (
            "Refactor code of a function without `exec`.",
            "When the message names another file, look there for `execfile` that is not called at once.",
        ),
    ),
    "experimental-refactoring": Explanation(
        "The refactoring is experimental: it might change behavior in cases that nobody has found yet. "
        "In this tool every refactoring is.",
        ('Ask the user, then give `"experimental": true` in `options`, and review the result.',),
    ),
    "expression-is-assignment-target": Explanation(
        "The selected expression is assigned to or deleted, so it is a place and has no value to extract.",
        ("Select the value on the right side, or the whole statement.",),
    ),
    "file-not-found": Explanation(
        "The file is not in the workspace.",
        ("Give the path relative to the workspace, or an absolute path of a file in it.", "Correct the workspace directory."),
    ),
    "file-not-parseable": Explanation(
        "CPython 2.7 cannot compile the file, so nothing is known about what it does.",
        (
            "Correct the error at the line that the message names.",
            "For code for Python 3, use RiktigRefactor.Python instead.",
        ),
    ),
    "frame-inspection": Explanation(
        "The selection can call code that reads `f_locals`; for Extract Method and Extract Variable, the function or code that "
        "it names uses stack frames, tracebacks, or closures. Such code could see the new function or variable.",
        (
            "Select less, so that the code that the message names is not called from the selection.",
            "Use Extract Non-capturing Lambda / IIFE, which refuses only code that reads `f_locals`.",
            "If the selection is `sys.exc_info()`, select only the type or the value of the exception.",
        ),
    ),
    "function-name-has-a-role": Explanation(
        "Python or a test framework looks up functions with such a name, and could call the new one.",
        ("Choose a name without `test`, `setup`, or `teardown` in it, and that does not start with `__` or `pytest_`.",),
    ),
    "function-name-taken": Explanation(
        "The name is a builtin, or the file or a submodule has it, or another file of the workspace may use it to look "
        "something up in the module. The new function could take the place of what the name means now.",
        ("Choose another name.",),
    ),
    "global-write": Explanation(
        "The selection has a `global` declaration, or assigns a variable declared `global`. "
        "In a new function the assignment would make a local variable instead.",
        ("Select less, so that the assignment or declaration is outside the selection.",),
    ),
    "internal-verification-failed": Explanation(
        "The result failed a check; this is a bug in the tool. Nothing was changed.",
        (
            "Report it at https://github.com/RiktigRefactor/RiktigRefactor.Python2/issues with a small example.",
            "Try a smaller or larger selection.",
        ),
    ),
    "invalid-function-name": Explanation(
        "The new name is not an identifier, or is a keyword.",
        ("Choose a name of ASCII letters, digits, and `_` that does not start with a digit and is no keyword of Python 2.7.",),
    ),
    "invalid-selection-pattern": Explanation(
        "The pattern is not a regular expression, or has the wrong number of groups.",
        (
            "Without a line and column, put exactly one capturing group around the target, and write other groups as `(?:...)`.",
            "Escape characters such as `(`, `.`, `*` and `[`.",
        ),
        "return (price \\* qty)\n",
    ),
    "invalid-selection": Explanation(
        "The selection is not one expression or whole statements of one block that fill their lines.",
        (
            "Select one whole expression, or whole statements from the first to the last.",
            "Mind precedence: in `a + b + c`, `b + c` is no expression, because Python evaluates `a + b` first.",
            "For Extract Variable, select an expression, not a statement.",
        ),
    ),
    "invalid-variable-name": Explanation(
        "The new name is not an identifier, is a keyword or `None`, or starts with two underscores.",
        ("Choose a name of ASCII letters, digits, and `_` that does not start with a digit or `__`.",),
    ),
    "list-comprehension-variable-escapes": Explanation(
        "The selected expression has a list comprehension, whose variable is one of the function in Python 2, and other code "
        "may read it. In the new function that variable would stay inside.",
        ("Select whole statements, so that the variable is returned.", "Select less, without the list comprehension."),
    ),
    "locals-in-function": Explanation(
        "The selection, or the function around selected statements, uses `locals`, or a Python file of the workspace uses it "
        "as a value. In a new function `locals` gives other variables.",
        (
            "Select an expression that does not use it; the rest of the function may.",
            "When the message names another file, look there for `locals` that is not called at once.",
        ),
    ),
    "may-run-at-interpreter-exit": Explanation(
        "The selection may run when the interpreter exits, after CPython 2.7 set the global variables to `None`: it is in a "
        "`__del__` method, a callback of a weak reference, or a clause of a suspended generator, or in a function that one of "
        "these names. The call would then not find the new function.",
        ("Use Extract Non-capturing Lambda / IIFE, whose function is not a global variable.",),
    ),
    "mixed-indentation": Explanation(
        "The file is indented with both tabs and spaces, so indenting the moved lines could change which block they are in.",
        ("Indent the whole file with spaces only, as a separate change.",),
    ),
    "no-place-for-function": Explanation(
        "The statement around the selection does not start its own line, so the function cannot go before it.",
        (
            "Put that statement on a line of its own, as a separate change.",
            "Use Extract Non-capturing Lambda / IIFE, which needs no place in the module.",
        ),
    ),
    "pattern-ambiguous": Explanation(
        "The pattern matches more than once, and the tool does not guess which place is meant.",
        ("Add the code before or after the target to the pattern, outside the group.",),
        "(price)               matches several places\ndef total\\((price),   matches only the parameter\n",
    ),
    "pattern-not-found": Explanation(
        "The pattern matches nowhere in the file.",
        (
            "Read the file again: it may have changed, or the target is in another file.",
            "Escape characters such as `(`, `.`, `*` and `[`, and match line breaks and indentation with `\\s+`.",
        ),
    ),
    "possibly-unbound-variable": Explanation(
        "A variable that the new function needs might not be assigned yet. Passing it would raise an exception where the "
        "code raised none, or raised it later.",
        (
            "Select the code that assigns the variable too.",
            "Assign the variable on every path before the selection, as a separate change.",
        ),
    ),
    "private-name-in-class": Explanation(
        "The selection has a `__x` name, which has another name outside the class, so a new function there would not find it.",
        (
            "Use Extract Non-capturing Lambda / IIFE, whose function stays in the class.",
            "Select less, without the private name.",
        ),
    ),
    "python27-not-usable": Explanation(
        "CPython 2.7.18 was not found or did not run, and the tool needs it to read the code.",
        (
            "Install CPython 2.7.18, and set `RIKTIG_PYTHON2` to its path, give `--python2`, or put `python2.7` on the `PATH`.",
            "For the MCP server, set that where the client starts the server, and start it again.",
        ),
    ),
    "return-in-selection": Explanation(
        "The selection contains `return`, and is not the end of the function's body. In a new function, `return` would leave "
        "only that one, and the rest of the function would run.",
        ("Select up to the end of the function's body.", "Select less, so that the `return` is outside the selection."),
    ),
    "selection-at-module-level": Explanation(
        "The selection is not in a function, so its variables are global, and any code may use them.",
        ("Select code in a function.", "Put the code in a function first, as a separate change."),
    ),
    "selection-in-class-body": Explanation(
        "The selection is directly in a class body, whose names a function cannot see.",
        ("Select code in a method.",),
    ),
    "selection-pattern-mismatch": Explanation(
        "The pattern does not describe the selected text, so the location may be wrong, and the tool would change other code.",
        (
            "Leave out the line and column, and put a group around the target, so that the tool finds it.",
            "Correct the line and column. Do not loosen the pattern.",
        ),
    ),
    "star-import": Explanation(
        "The function has `import *`; or for Extract Method, a star import may bind the new name in the file, or copy it to "
        "another file. It is not known which names a star import binds.",
        (
            "Import the names one by one, as a separate change.",
            "For Extract Method, when another file has the star import, choose a name that starts with an underscore.",
        ),
    ),
    "statement-not-supported": Explanation(
        "No assignment can go before the statement around the selection, or the selection is in a part of it that is not "
        "supported.",
        (
            "Use Extract Method, or Extract Non-capturing Lambda / IIFE, which add no statement before it.",
            "If the statement shares its line with another, put it on a line of its own, as a separate change.",
        ),
    ),
    "syntax-not-supported": Explanation(
        "The selection has syntax that is not on the allow-list, or the code is nested too deeply, so the tool has no proof "
        "that moving it is safe.",
        ("Select less, without the syntax that the message names.",),
    ),
    "too-many-parameters": Explanation(
        "The new function would need more than 255 arguments, which Python 2.7 does not allow.",
        ("Select less.",),
    ),
    "truth-test-count-changes": Explanation(
        "An operand of a condition would be tested for truth twice, and testing it can run code.",
        ("Select one operand, or the whole statement.",),
        "if a and b:  # refused for `a and b`; select `a`, or the whole `if`\n    run()\n",
    ),
    "unsupported-encoding": Explanation(
        "The file is not UTF-8, Latin-1, or ASCII, and the tool cannot write other encodings safely.",
        ("Save the file as UTF-8 with a `# coding: utf-8` line, as a separate change.",),
    ),
    "unsupported-line-break": Explanation(
        "The file has a carriage return without a line feed, which Python and other tools count differently as a line.",
        ("Save the file with `\\n` or `\\r\\n` line breaks, as a separate change.",),
    ),
    "unsupported-scoping": Explanation(
        "The scopes that CPython reports do not match the syntax tree, so it is not known what each name means.",
        ("Report it at https://github.com/RiktigRefactor/RiktigRefactor.Python2/issues with a small example.",),
    ),
    "variable-name-taken": Explanation(
        "The function, or code in it, already uses the name, and the new variable would take its place.",
        ("Choose another name.",),
    ),
    "vars-in-function": Explanation(
        "The selection, or the function around selected statements, uses `vars` or `dir`, or a Python file of the workspace "
        "uses one as a value. In a new function these can give other variables.",
        (
            "Select an expression that does not use them; the rest of the function may.",
            "When the message names another file, look there for `vars` or `dir` that is not called at once.",
        ),
    ),
    "writes-lost-on-exception": Explanation(
        "An exception could lose an assignment that later code reads: when the new function raises, it returns nothing, and "
        "the variable keeps its old value.",
        (
            "Select the whole `try` or `with` statement.",
            "Select less, so that the selection ends with its only assignment that later code reads.",
        ),
    ),
    "yield-in-selection": Explanation(
        "The selection contains `yield`, which would make the new function a generator.",
        ("Select less, so that the `yield` is outside the selection.",),
    ),
}


class UnknownCodeError(Exception):
    def __init__(self, code: str):
        super().__init__(f"riktig-py2 has no refusal code {code!r}. It has: {', '.join(sorted(EXPLANATIONS))}.")


def explain(code: str) -> dict[str, Any]:
    """The protocol's explanation of a code. Raises `UnknownCodeError`."""
    if code not in EXPLANATIONS:
        raise UnknownCodeError(code)
    explanation = EXPLANATIONS[code]
    result: dict[str, Any] = {"code": code, "meaning": explanation.meaning, "nextSteps": list(explanation.next_steps)}
    if explanation.example is not None:
        result["example"] = explanation.example
    return result


def text_of(explanation: dict[str, Any]) -> str:
    lines = [explanation["code"], "", explanation["meaning"], "", "What to do:"]
    lines += [f"- {step}" for step in explanation["nextSteps"]]
    if "example" in explanation:
        lines += ["", "Example:", "", explanation["example"].rstrip("\n")]
    return "\n".join(lines) + "\n"
