from __future__ import annotations

import os
import subprocess
from pathlib import Path

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.new_name import BUILTINS_OF_PYTHON_27, KEYWORDS_OF_PYTHON_27
from riktigrefactor_py2.workspace import files_of


def test_keywords_and_builtins_are_those_of_python27(python27: Python27) -> None:
    program = "import keyword, __builtin__; print ' '.join(keyword.kwlist + dir(__builtin__))"
    names = subprocess.run([python27.path, "-c", program], capture_output=True, text=True, check=True).stdout.split()
    public_names = {name for name in names if not name.startswith("_")}
    only_on_windows = {"WindowsError"} if os.name == "nt" else set()
    assert public_names == {*KEYWORDS_OF_PYTHON_27.split(), *BUILTINS_OF_PYTHON_27.split()} | only_on_windows


def test_installed_packages_and_virtual_environments_are_not_files_of_the_workspace(tmp_path: Path) -> None:
    names = [
        "shop/order.py",
        ".tox/order.py",
        "venv/bin/activate",
        "venv/lib/python2.7/six.py",
        "env/Scripts/activate.bat",
        "env/Lib/six.py",
        "python/pyvenv.cfg",
        "python/six.py",
        "vendor/site-packages/six.py",
    ]
    for name in names:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("")
    assert [path.relative_to(tmp_path).as_posix() for path in files_of(tmp_path)] == ["shop/order.py"]
