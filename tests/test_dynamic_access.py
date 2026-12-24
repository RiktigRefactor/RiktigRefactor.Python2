"""Code elsewhere in the program that may see the new variable or function refuses what it refuses in RiktigRefactor.Python."""

from __future__ import annotations

from pathlib import Path

import pytest

from riktigrefactor_py2.extract_iife import extract_iife
from riktigrefactor_py2.extract_method import extract_method
from riktigrefactor_py2.extract_variable import extract_variable
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import parsed
from riktigrefactor_py2.workspace import Workspace

ORDER = "def total(price, qty):\n    cost = price * qty\n    return cost\n"
ORDER_THAT_NAMES_OTHER = "import other\ndef total(price, qty):\n    cost = price * qty\n    return other.other(cost, qty)\n"
SELECTED = "price * qty"
OTHER = """\
import gc, imp, importlib, inspect, os, sys, traceback, types, weakref
def other(x, f):
    return {}
"""
DYNAMIC = "dynamic-access-possible"
FRAMES = "frame-inspection"


def refusals(tmp_path: Path, python27: Python27, order: str, other: str, other_name: str = "other.py") -> list[str | None]:
    path = tmp_path / "order.py"
    path.write_text(order, newline="\n")
    (tmp_path / other_name).write_text(other, newline="\n")
    file, workspace = parsed(python27, path.read_bytes()), Workspace(tmp_path, path)
    start = order.index(SELECTED)
    selection = file.position_of(start), file.position_of(start + len(SELECTED))
    codes: list[str | None] = []
    for refactor in (
        lambda: extract_iife(file, *selection, workspace, python27),
        lambda: extract_method(file, *selection, "moved", workspace, python27),
        lambda: extract_variable(file, *selection, "moved", workspace, python27),
    ):
        try:
            refactor()
            codes.append(None)
        except RefusalError as refusal:
            codes.append(refusal.code)
    return codes


@pytest.mark.parametrize(
    ("code", "extract_iife", "extract_method", "extract_variable"),
    [
        ("traceback.format_exc()", None, None, None),
        ("sys.exc_info()", None, FRAMES, FRAMES),
        ("sys.exc_info()[0]", None, None, None),
        ("sys.exc_info()[:2]", None, None, None),
        ("sys.exc_info()[2]", None, FRAMES, FRAMES),
        ("sys.exc_info()[-1]", None, FRAMES, FRAMES),
        ("sys.exc_info()[x]", None, FRAMES, FRAMES),
        ("sys.exc_info()[1:]", None, FRAMES, FRAMES),
        ("sys.exc_info()[:3]", None, FRAMES, FRAMES),
        ("sys.exc_info", None, FRAMES, FRAMES),
        ("f(*sys.exc_info())", None, FRAMES, FRAMES),
        ("traceback.format_exception(*sys.exc_info())", None, FRAMES, FRAMES),
        ("sys.exc_info()[0], sys.exc_info()[1].tb_frame", None, FRAMES, FRAMES),
        ("sys._getframe()", None, FRAMES, FRAMES),
        ("inspect.stack()", None, FRAMES, FRAMES),
        ("gc.get_objects()", None, FRAMES, FRAMES),
        ("sys.settrace(f)", None, FRAMES, FRAMES),
        ("f.func_closure", None, FRAMES, FRAMES),
        ("getattr(x, 'f_locals')", None, FRAMES, FRAMES),
        ("f.func_code", None, None, None),
        ("types.FunctionType(f.func_code, {})", None, None, None),
        ("weakref.ref(x, f)", None, None, None),
        ("eval(x)", None, DYNAMIC, None),
        ("execfile(x)", None, DYNAMIC, None),
        ("input()", None, DYNAMIC, None),
        ("compile(x, x, 'exec')", None, DYNAMIC, None),
        ("f(eval)", "eval-in-function", "eval-in-function", "eval-in-function"),
        ("f(locals)", "locals-in-function", "locals-in-function", "locals-in-function"),
        ("f(vars)", "vars-in-function", "vars-in-function", "vars-in-function"),
        ("f(input)\n\ninput = raw_input", None, None, None),
        ("f(eval)\n\nfrom safe import eval", None, None, None),
        ("sys.modules", None, DYNAMIC, None),
        ("f.func_globals", None, DYNAMIC, None),
        ("'__main__' == x", None, DYNAMIC, None),
        ("x == '__main__'", None, None, None),
        ("vars(os)", None, DYNAMIC, None),
        ("os.__dict__", None, DYNAMIC, None),
        ("x.__dict__", None, None, None),
        ("__import__(x)", None, None, None),
        ("importlib.import_module(x)", None, None, None),
        ("reload(x)", None, None, None),
        ("__import__(x), x.__dict__", None, DYNAMIC, None),
        ("setattr(x, 'y', 1)", None, None, None),
        ("dir()", None, None, None),
        ("vars(x)", None, None, None),
        ("globals()", None, None, None),
    ],
)
def test_code_that_the_function_names(
    tmp_path: Path,
    python27: Python27,
    code: str,
    extract_iife: str | None,
    extract_method: str | None,
    extract_variable: str | None,
) -> None:
    expected = [extract_iife, extract_method, extract_variable]
    assert refusals(tmp_path, python27, ORDER_THAT_NAMES_OTHER, OTHER.format(code)) == expected


@pytest.mark.parametrize(
    ("statements", "refusal"),
    [
        ("raise ValueError, None, sys.exc_info()[2]", None),
        ("info = sys.exc_info(); raise info[0], info[1], info[2]", None),
        ("kind, value, tb = sys.exc_info(); raise kind, value, tb", None),
        ("kind, value, tb = info = sys.exc_info(); del tb; return value, info[0]", None),
        ("tb = sys.exc_info()[2]; tb = tb; raise x, None, tb", None),
        ("def again(): raise x, None, tb\n    tb = sys.exc_info()[2]; again()", None),
        ("kind, value, tb = sys.exc_info(); f(tb)", FRAMES),
        ("kind, value, tb = sys.exc_info(); return tb.tb_lineno", FRAMES),
        ("def later(): return tb\n    tb = sys.exc_info()[2]; f(later)", FRAMES),
        ("info = sys.exc_info(); f(info)", FRAMES),
        ("info = sys.exc_info(); other = info; f(other)", FRAMES),
        ("info = sys.exc_info(); f(locals())", FRAMES),
        ("info = sys.exc_info(); exec x", FRAMES),
        ("x.info = sys.exc_info()", FRAMES),
        ("global info; info = sys.exc_info()", FRAMES),
        ("raise sys.exc_info()[2]", FRAMES),
        ("(kind, value), tb = sys.exc_info()", FRAMES),
        ("from sys import exc_info as current; return current()[0]", FRAMES),
    ],
)
def test_traceback_in_a_function_that_the_function_names(
    tmp_path: Path, python27: Python27, statements: str, refusal: str | None
) -> None:
    other = f"import sys\ndef other(x, f):\n    {statements}\n"
    assert refusals(tmp_path, python27, ORDER_THAT_NAMES_OTHER, other) == [None, refusal, refusal]


@pytest.mark.parametrize(
    "code",
    [
        "sys.exc_info()",
        "sys._getframe()",
        "getattr(x, 'f_locals')",
        "eval(x)",
        "sys.modules",
        "f.func_globals",
        "vars(os)",
        "__import__(x), x.__dict__",
    ],
)
def test_code_that_the_function_does_not_name(tmp_path: Path, python27: Python27, code: str) -> None:
    assert refusals(tmp_path, python27, ORDER, OTHER.format(code)) == [None, None, None]


@pytest.mark.parametrize("code", ["globals()", "locals()", "vars(x)"])
def test_code_that_only_matters_in_the_same_file(tmp_path: Path, python27: Python27, code: str) -> None:
    order = ORDER.replace("return cost", "return other(cost, qty)")
    assert refusals(tmp_path, python27, order + OTHER.format(code), "") == [None, DYNAMIC, None]


@pytest.mark.parametrize("code", ["f'{x}'", "f'{sys.exc_info()}'", "f'{eval(x)}'"])
def test_file_that_python27_cannot_compile(tmp_path: Path, python27: Python27, code: str) -> None:
    assert refusals(tmp_path, python27, ORDER, f"print({code})\n") == [None, None, None]
