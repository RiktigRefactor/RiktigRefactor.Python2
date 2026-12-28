"""The files of the workspace, and the syntax trees that CPython 2.7 reports for the Python ones."""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.syntax_tree import Node

T = TypeVar("T")
PYTHON_SUFFIXES = {".py", ".pyw", ".pyx", ".pxd", ".pxi"}
VIRTUAL_ENVIRONMENT_MARKERS = ("pyvenv.cfg", "bin/activate", "Scripts/activate.bat")
CONFIGURATION_SUFFIXES = {
    "", ".cfg", ".conf", ".html", ".in", ".ini", ".json", ".md", ".rst", ".toml", ".txt", ".xml", ".yaml", ".yml", ".zcml",
}  # fmt: skip


@dataclass(frozen=True, eq=False)
class PythonFile:
    name: str
    """The path in the workspace, with `/`."""
    data: bytes
    text: str
    """As Latin-1."""

    @property
    def module(self) -> tuple[str, ...]:
        return module_at(self.name)


@dataclass(frozen=True)
class Workspace:
    root: Path
    edited_file: Path
    _python_files: list[PythonFile] = field(default_factory=list, compare=False, repr=False)
    _trees: dict[str, Node | None] = field(default_factory=dict, compare=False, repr=False)
    _results: dict[Any, Any] = field(default_factory=dict, compare=False, repr=False)

    @property
    def edited_module(self) -> tuple[str, ...]:
        return module_at(self._name_of(self.edited_file))

    def _name_of(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix() if path.is_relative_to(self.root) else path.name

    def other_python_files(self) -> list[PythonFile]:
        if not self._python_files:
            for path in files_of(self.root):
                data = path.read_bytes()
                text = data.decode("latin-1")
                if is_python(path, text):
                    self._python_files.append(PythonFile(self._name_of(path), data, text))
        edited_file = self._name_of(self.edited_file)
        return [file for file in self._python_files if file.name != edited_file]

    def trees_of(self, files: list[PythonFile], python27: Python27) -> list[tuple[PythonFile, Node | None]]:
        """No tree for a file that CPython 2.7 cannot compile."""
        new = [file for file in files if file.name not in self._trees]
        reports = python27.reports_on([file.data for file in new]) if new else []
        for file, report in zip(new, reports, strict=True):
            self._trees[file.name] = None if "error" in report else Node(report["tree"])
        return [(file, self._trees[file.name]) for file in files]

    def once(self, key: Any, compute: Callable[[], T]) -> T:
        if key not in self._results:
            self._results[key] = compute()
        return self._results[key]

    def other_trees(self, mentions: re.Pattern[str], python27: Python27) -> list[tuple[PythonFile, Node | None]]:
        """Of every other Python file whose text matches."""
        return self.trees_of([file for file in self.other_python_files() if mentions.search(file.text)], python27)


def module_at(name: str) -> tuple[str, ...]:
    """The parts of the dotted name of the file as a module, when the root of the workspace is on the import path."""
    parts = tuple(name.rpartition(".")[0].split("/")) if "." in name.rpartition("/")[2] else tuple(name.split("/"))
    return parts[:-1] if parts[-1] == "__init__" and len(parts) > 1 else parts


def files_of(root: Path) -> Iterator[Path]:
    for directory, subdirectories, names in os.walk(root):
        subdirectories[:] = [name for name in subdirectories if not _is_outside_the_program(Path(directory, name))]
        for name in names:
            path = Path(directory, name)
            if path.suffix.lower() in PYTHON_SUFFIXES | CONFIGURATION_SUFFIXES and path.is_file():
                yield path


def _is_outside_the_program(directory: Path) -> bool:
    """Caches, the data of version control, installed packages, and virtual environments."""
    name = directory.name
    is_environment = any((directory / marker).exists() for marker in VIRTUAL_ENVIRONMENT_MARKERS)
    return name.startswith(".") or name in {"__pycache__", "site-packages", "dist-packages"} or is_environment


def is_python(path: Path, text: str) -> bool:
    return path.suffix.lower() in PYTHON_SUFFIXES or (text.startswith("#!") and "python" in text.partition("\n")[0])
