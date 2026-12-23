from __future__ import annotations

import os
import subprocess

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.new_name import BUILTINS_OF_PYTHON_27, KEYWORDS_OF_PYTHON_27


def test_keywords_and_builtins_are_those_of_python27(python27: Python27) -> None:
    program = "import keyword, __builtin__; print ' '.join(keyword.kwlist + dir(__builtin__))"
    names = subprocess.run([python27.path, "-c", program], capture_output=True, text=True, check=True).stdout.split()
    public_names = {name for name in names if not name.startswith("_")}
    only_on_windows = {"WindowsError"} if os.name == "nt" else set()
    assert public_names == {*KEYWORDS_OF_PYTHON_27.split(), *BUILTINS_OF_PYTHON_27.split()} | only_on_windows
