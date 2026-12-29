from __future__ import annotations

import codecs
import json
import sys
from pathlib import Path
from typing import Any

import pytest
from approvaltests import verify
from approvaltests.core.options import Options

from riktigrefactor_py2 import cli, interpreter
from riktigrefactor_py2.cli import main
from riktigrefactor_py2.commit_message import CommitMessage, commit_message

ORDER = "def total(price, qty):\n    return price * qty\n"


@pytest.fixture
def order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "order.py"
    path.write_text(ORDER, newline="\n")  # the same bytes on every platform
    return path


def extract(*options: str) -> int:
    return main(["extract-iife", "--file", "order.py", *options])


def test_previews_a_diff(order: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
    --- a/order.py
    +++ b/order.py
    @@ -1,2 +1,2 @@
     def total(price, qty):
    -    return price * qty
    +    return (lambda price, qty: price * qty)(price, qty)
    """
    assert extract("--range", "2:12-2:23") == 0
    verify(capsys.readouterr().out, options=Options().inline())
    assert order.read_text() == ORDER


def test_extract_variable(order: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
    --- a/order.py
    +++ b/order.py
    @@ -1,2 +1,3 @@
     def total(price, qty):
    -    return price * qty
    +    cost = price * qty
    +    return cost
    """
    assert main(["extract-variable", "--file", "order.py", "--range", "2:12-2:23", "--new-name", "cost"]) == 0
    verify(capsys.readouterr().out, options=Options().inline())


@pytest.mark.parametrize(
    ("other_file", "content", "can_assign"),
    [
        ("shop.py", "import order\norder.show = None\n", True),
        ("shop.py", "import order\nfor order.show in (1, 2): pass\n", True),
        ("shop.py", "import order\ndel order.show\n", True),
        ("shop.py", "import order\npatch.multiple(order, show=None)\n", True),
        ("shop.py", "import order\nsetattr(order, name, None)\n", True),
        ("shop.py", "import order\nvars(order).update(names)\n", True),
        ("shop.py", "import order\nreload(order)\n", True),
        ("shop.py", "import sys\nsys.modules[name].show = None\n", True),
        ("shop.py", "__import__(name).show = None\n", True),
        ("shop.py", "exec code in names\n", True),
        ("python3.py", "print(f'{order}'); order.show = None\n", True),
        ("shop.py", "import order\norder.show(1)\n", False),
        ("shop.py", "import order\norder.hide = None\n", False),
        ("shop.py", "def set(order):\n    order.show = None\n", False),
        ("shop.py", "patch('order.show')\n", False),
        ("shop.py", "setattr(value, name, None)\n", False),
        ("python3.py", "print(f'{orders}')\n", False),
        ("shop.py", "show = 1  # order.show = 1\n", False),
    ],
)
def test_global_function_assigned_in_another_file(
    order: Path, capsys: pytest.CaptureFixture[str], other_file: str, content: str, can_assign: bool
) -> None:
    order.write_text("def show(value):\n    print value\n\n\ndef run(load):\n    show(load())\n")
    (order.parent / other_file).write_text(content)
    main(["extract-variable", "--file", "order.py", "--range", "6:10-6:16", "--new-name", "loaded", "--json"])
    result = json.loads(capsys.readouterr().out)
    assert [reason["code"] for reason in result.get("reasons", [])] == (["evaluation-order-changes"] if can_assign else [])


def test_apply_writes_the_file(order: Path) -> None:
    assert extract("--range", "2:12-2:23", "--apply") == 0
    assert "(lambda price, qty: price * qty)(price, qty)" in order.read_text()


def test_apply_does_not_write_a_file_that_changed_meanwhile(
    order: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def change_the_file(*arguments: Any) -> CommitMessage:
        order.write_text("changed = True\n")
        return commit_message(*arguments)

    monkeypatch.setattr(cli, "commit_message", change_the_file)
    assert extract("--range", "2:12-2:23", "--apply", "--commit-message") == 2
    output = capsys.readouterr()
    assert (output.out, order.read_text()) == ("", "changed = True\n")
    assert "order.py changed while the tool worked" in output.err


def test_json_result(order: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert extract("--range", "2:12-2:23", "--json") == 0
    assert json.loads(capsys.readouterr().out) == {
        "status": "success",
        "workspaceRoot": str(order.parent),
        "edits": [
            {
                "file": "order.py",
                "start": {"line": 2, "column": 12},
                "end": {"line": 2, "column": 23},
                "newText": "(lambda price, qty: price * qty)(price, qty)",
            }
        ],
        "warnings": [],
    }


def test_json_refusal(order: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert extract("--range", "2:5-2:11", "--json") == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "refused"
    assert result["reasons"][0]["code"] == "invalid-selection"


@pytest.mark.parametrize(
    ("options", "code"),
    [
        (["--selection-pattern", r"return (price \* qty)"], None),
        (["--range", "2:12-2:23", "--selection-pattern", r"price \* qty"], None),
        (["--range", "2:12-2:23", "--selection-pattern", r"price \+ qty"], "selection-pattern-mismatch"),
        (["--selection-pattern", "(cost)"], "pattern-not-found"),
        (["--selection-pattern", "(price)"], "pattern-ambiguous"),
        (["--selection-pattern", "price"], "invalid-selection-pattern"),
        (["--selection-pattern", "("], "invalid-selection-pattern"),
        ([], "invalid-selection"),
    ],
)
def test_selection_pattern(order: Path, capsys: pytest.CaptureFixture[str], options: list[str], code: str | None) -> None:
    extract("--json", *options)
    result = json.loads(capsys.readouterr().out)
    assert [reason["code"] for reason in result.get("reasons", [])] == ([code] if code else [])


def test_pattern_in_a_file_with_crlf_and_a_byte_order_mark(order: Path) -> None:
    crlf = codecs.BOM_UTF8 + ORDER.replace("\n", "\r\n").encode()
    order.write_bytes(crlf)
    assert extract("--selection-pattern", r"\n    return (price \* qty)", "--apply") == 0
    assert order.read_bytes() == crlf.replace(b"return price * qty", b"return (lambda price, qty: price * qty)(price, qty)")


def test_file_without_a_final_line_break(order: Path) -> None:
    order.write_text("def run(a):\n    a += 1\n    print a")
    assert extract("--range", "2:5-3:12", "--apply") == 0
    assert order.read_text() == (
        "def run(a):\n    def _extracted1(a):\n        a += 1\n        print a\n        return a\n    a = _extracted1(a)"
    )


@pytest.mark.parametrize(
    ("content", "code"),
    [
        (b"def f(:\n", "file-not-parseable"),
        (b"x = '\xe9'\n", "file-not-parseable"),
        (b"# coding: koi8-r\nx = 1\n", "unsupported-encoding"),
        (b"x = 1\ry = 2\r", "unsupported-line-break"),
    ],
)
def test_files_that_cannot_be_refactored(order: Path, capsys: pytest.CaptureFixture[str], content: bytes, code: str) -> None:
    order.write_bytes(content)
    assert extract("--range", "1:1-1:2", "--json") in {1, 2}
    assert json.loads(capsys.readouterr().out)["reasons"][0]["code"] == code


def test_file_outside_the_workspace_is_refused(order: Path) -> None:
    assert main(["extract-iife", "--file", "../order.py", "--range", "1:1-1:2"]) == 2


def test_python_3_is_not_accepted_as_the_interpreter(
    order: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(interpreter.ENVIRONMENT_VARIABLE, sys.executable)
    assert extract("--range", "2:12-2:23", "--json") == 2
    assert json.loads(capsys.readouterr().out)["reasons"][0]["code"] == "python27-not-usable"


def extract_method(*options: str) -> int:
    return main(["extract-method", "--file", "order.py", "--range", "2:12-2:23", *options])


def test_extract_method_previews_a_diff(order: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
    --- a/order.py
    +++ b/order.py
    @@ -1,2 +1,5 @@
    +def multiplied(price, qty):
    +    return price * qty
    +
     def total(price, qty):
    -    return price * qty
    +    return multiplied(price, qty)
    """
    assert extract_method("--new-name", "multiplied") == 0
    verify(capsys.readouterr().out, options=Options().inline())


def test_extract_method_lists_both_edits(order: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert extract_method("--new-name", "multiplied", "--json") == 0
    edits = json.loads(capsys.readouterr().out)["edits"]
    assert [edit["start"]["line"] for edit in edits] == [1, 2]


@pytest.mark.parametrize(
    ("other_file", "content", "is_taken"),
    [
        ("shop.py", "import order\norder.multiplied\n", True),
        ("shop.py", "from order import multiplied\n", True),
        ("shop.py", "from . import order\norder.multiplied\n", True),
        ("shop.py", "patch('order.multiplied')\n", True),
        ("shop.py", "print('an old\\nmultiplied')\n", False),
        ("shop.py", "def multiplied(shop): return shop.multiplied\n", False),
        ("shop.py", "__import__(name).multiplied\n", True),
        ("python3.py", "print(f'{multiplied}')\n", True),
        ("shop.py", "# not multiplied\n", False),
        ("run-shop", "#!/usr/bin/python\nfrom order import multiplied\n", True),
        ("setup.cfg", "main = order:multiplied\n", True),
        ("README.md", "The price is multiplied.\n", False),
        (".venv/shop.py", "multiplied\n", False),
    ],
)
def test_name_in_another_file(
    order: Path, capsys: pytest.CaptureFixture[str], other_file: str, content: str, is_taken: bool
) -> None:
    path = order.parent / other_file
    path.parent.mkdir(exist_ok=True)
    path.write_text(content)
    extract_method("--new-name", "multiplied", "--json")
    result = json.loads(capsys.readouterr().out)
    assert [reason["code"] for reason in result.get("reasons", [])] == (["function-name-taken"] if is_taken else [])


@pytest.mark.parametrize("name", ["2x", "a b", "with", "", "caf\u00e9"])
def test_invalid_function_name(order: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    assert extract_method("--new-name", name, "--json") == 1
    assert json.loads(capsys.readouterr().out)["reasons"][0]["code"] == "invalid-function-name"


@pytest.mark.parametrize(
    "name", ["__len__", "__x", "_Order__x", "test_total", "_test", "setUpModule", "tearDown", "pytest_configure"]
)
def test_function_name_with_a_role(order: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    assert extract_method("--new-name", name, "--json") == 1
    assert json.loads(capsys.readouterr().out)["reasons"][0]["code"] == "function-name-has-a-role"
