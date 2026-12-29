"""`--commit-message` (the specification's commit-message-generation.md)."""

from __future__ import annotations

import json
import textwrap
from dataclasses import replace
from pathlib import Path

import pytest
from approvaltests import verify
from approvaltests.core.options import Options

from riktigrefactor_py2.cli import main
from riktigrefactor_py2.commit_message import commit_message
from riktigrefactor_py2.protocol import RefactoringWarning, WarningKind
from riktigrefactor_py2.refactoring import Request, Success, refactor
from riktigrefactor_py2.version import VERSION

ORDER = textwrap.dedent("""\
    class Order(object):
        def total(self, price, qty):
            return price * qty


    def label(price):
        def text(times=price * 2):
            print price
            return times
        return text


    double = lambda price: price * 2
    """)


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    (tmp_path / "order.py").write_text(ORDER, newline="\n")
    return tmp_path


def request(workspace: Path, refactoring: str, selection_pattern: str, **options: object) -> Request:
    return Request(refactoring, str(workspace), "order.py", None, selection_pattern, options)


def message_of(success: Success) -> str:
    return str(commit_message(success, None)).replace(VERSION, "VERSION")


def message_for(*arguments: str | Path, **options: object) -> str:
    return message_of(refactor(request(*arguments, **options), None))


def test_extract_iife(workspace: Path) -> None:
    """
    . r Extract IIFE in `Order.total`

    Behavior-preserving Extract IIFE across 1 file (1 edit).

    Refactor: extract-iife python2 order.py:3:16-3:27
    Refactor-Tool: riktig-py2 VERSION
    """
    verify(message_for(workspace, "extract-iife", r"return (price \* qty)"), options=Options().inline())


def test_extract_method(workspace: Path) -> None:
    """
    . r Extract Method `multiplied` from `Order.total`

    Behavior-preserving Extract Method across 1 file (2 edits).

    Refactor: extract-method python2 order.py:3:16-3:27 {"newName":"multiplied"}
    Refactor-Tool: riktig-py2 VERSION
    """
    message = message_for(workspace, "extract-method", r"return (price \* qty)", newName="multiplied")
    verify(message, options=Options().inline())


def test_extract_variable(workspace: Path) -> None:
    """
    . r Extract Variable `subtotal` in `Order.total`

    Behavior-preserving Extract Variable across 1 file (2 edits).

    Refactor: extract-variable python2 order.py:3:16-3:27 {"newName":"subtotal"}
    Refactor-Tool: riktig-py2 VERSION
    """
    message = message_for(workspace, "extract-variable", r"return (price \* qty)", newName="subtotal")
    verify(message, options=Options().inline())


@pytest.mark.parametrize(
    ("selection_pattern", "place"),
    [
        (r"(print price)", " in `label.text`"),
        (r"times=(price \* 2)", " in `label`"),
        (r"lambda price: (price \* 2)", ""),
    ],
    ids=["statements of a nested function", "default argument", "lambda of the module"],
)
def test_the_subject_names_the_function_whose_code_is_selected(workspace: Path, selection_pattern: str, place: str) -> None:
    subject = message_for(workspace, "extract-iife", selection_pattern).splitlines()[0]
    assert subject == f". r Extract IIFE{place}"


def test_extract_method_from_a_lambda_of_the_module(workspace: Path) -> None:
    message = message_for(workspace, "extract-method", r"lambda price: (price \* 2)", newName="doubled")
    assert message.splitlines()[0] == ". r Extract Method `doubled`"


def test_the_trailer_has_the_sorted_options_without_the_opt_in(workspace: Path) -> None:
    options = {"newName": "subtotal", "experimental": True, "allowCallerInfoChanges": True}
    message = message_for(workspace, "extract-variable", r"return (price \* qty)", **options)
    assert ' order.py:3:16-3:27 {"allowCallerInfoChanges":true,"newName":"subtotal"}\n' in message


MAY_BREAK = RefactoringWarning("framework-may-use", "", WarningKind.SOMETHING_MAY_BREAK)
ALSO_MAY_BREAK = RefactoringWarning("dynamic-access", "", WarningKind.SOMETHING_MAY_BREAK)
VISIBLE_OUTSIDE = RefactoringWarning("visible-outside-workspace", "", WarningKind.CODE_OUTSIDE_MAY_BE_AFFECTED)
COMMENT_LOST = RefactoringWarning("comment-lost", "", WarningKind.SOMETHING_ELSE)


def message_with(workspace: Path, *warnings: RefactoringWarning) -> str:
    success = refactor(request(workspace, "extract-iife", r"return (price \* qty)"), None)
    return message_of(replace(success, warnings=warnings))


def test_a_warning_that_something_may_break(workspace: Path) -> None:
    """
    ! r Extract IIFE in `Order.total`

    Extract IIFE across 1 file (1 edit).
    Behavior may change: warned dynamic-access, framework-may-use, visible-outside-workspace.

    Refactor: extract-iife python2 order.py:3:16-3:27
    Refactor-Tool: riktig-py2 VERSION
    """
    message = message_with(workspace, VISIBLE_OUTSIDE, MAY_BREAK, ALSO_MAY_BREAK, MAY_BREAK, COMMENT_LOST)
    verify(message, options=Options().inline())


def test_a_warning_about_code_outside_the_workspace(workspace: Path) -> None:
    """
    . r Extract IIFE in `Order.total`

    Behavior-preserving Extract IIFE across 1 file (1 edit).
    Code outside the workspace may be affected: warned visible-outside-workspace.

    Refactor: extract-iife python2 order.py:3:16-3:27
    Refactor-Tool: riktig-py2 VERSION
    """
    verify(message_with(workspace, VISIBLE_OUTSIDE), options=Options().inline())


def test_another_warning_does_not_change_the_message(workspace: Path) -> None:
    assert message_with(workspace, COMMENT_LOST) == message_with(workspace)


def extract_iife(workspace: Path, *options: str) -> int:
    pattern = r"return (price \* qty)"
    return main(["extract-iife", "--workspace", str(workspace), "--file", "order.py", "--selection-pattern", pattern, *options])


def test_the_command_line_prints_the_message_after_the_diff(workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
    --- a/order.py
    +++ b/order.py
    @@ -1,6 +1,6 @@
     class Order(object):
         def total(self, price, qty):
    -        return price * qty
    +        return (lambda price, qty: price * qty)(price, qty)


     def label(price):

    . r Extract IIFE in `Order.total`

    Behavior-preserving Extract IIFE across 1 file (1 edit).

    Refactor: extract-iife python2 order.py:3:16-3:27
    Refactor-Tool: riktig-py2 VERSION
    """
    assert extract_iife(workspace, "--commit-message") == 0
    printed = capsys.readouterr().out.replace(VERSION, "VERSION")
    verify("\n".join(line.rstrip() for line in printed.splitlines()), options=Options().inline())


def test_the_json_result_has_the_message_only_on_request(workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    extract_iife(workspace, "--json")
    without = json.loads(capsys.readouterr().out)
    extract_iife(workspace, "--json", "--commit-message")
    result = json.loads(capsys.readouterr().out)
    commit = result.pop("commit")
    assert result == without
    assert commit["subject"] == ". r Extract IIFE in `Order.total`"
    assert commit["body"].startswith("Behavior-preserving")
    assert commit["trailer"].splitlines()[1] == f"Refactor-Tool: riktig-py2 {VERSION}"
