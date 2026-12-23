"""Refuses a name for a new function of the module unless nothing else can mean it or look it up."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import Node

KEYWORDS_OF_PYTHON_27 = """
    and as assert break class continue def del elif else except exec finally for from global if import in is lambda not
    or pass print raise return try while with yield
"""
BUILTINS_OF_PYTHON_27 = """
    ArithmeticError AssertionError AttributeError BaseException BufferError BytesWarning DeprecationWarning EOFError
    Ellipsis EnvironmentError Exception False FloatingPointError FutureWarning GeneratorExit IOError ImportError
    ImportWarning IndentationError IndexError KeyError KeyboardInterrupt LookupError MemoryError NameError None
    NotImplemented NotImplementedError OSError OverflowError PendingDeprecationWarning ReferenceError RuntimeError
    RuntimeWarning StandardError StopIteration SyntaxError SyntaxWarning SystemError SystemExit TabError True TypeError
    UnboundLocalError UnicodeDecodeError UnicodeEncodeError UnicodeError UnicodeTranslateError UnicodeWarning
    UserWarning ValueError Warning ZeroDivisionError abs all any apply basestring bin bool buffer bytearray bytes
    callable chr classmethod cmp coerce compile complex copyright credits delattr dict dir divmod enumerate eval
    execfile exit file filter float format frozenset getattr globals hasattr hash help hex id input int intern
    isinstance issubclass iter len license list locals long map max memoryview min next object oct open ord pow print
    property quit range raw_input reduce reload repr reversed round set setattr slice sorted staticmethod str sum super
    tuple type unichr unicode vars xrange zip
"""
BUILTINS_ELSEWHERE = {"WindowsError", "_"}
FOUND_BY_TEST_FRAMEWORKS = re.compile(
    r"(.*_)?test.*|(.*_)?set_?up.*|(.*_)?tear_?down.*|pytest_.*|load_tests|additional_tests", re.IGNORECASE
)
FOUND_BY_IPYTHON = {"load_ipython_extension", "unload_ipython_extension"}
PRIVATE_NAME_OF_A_CLASS = re.compile(r"_\w*[^_]\w*__\w+")
WORD_START = r"(?:(?<![A-Za-z0-9_])|\\[abfnrtv]|\\[0-7]{1,3}|\\x[0-9a-fA-F]{2}|\\u[0-9a-fA-F]{4}|\\U[0-9a-fA-F]{8})"
WORD_END = r"(?![A-Za-z0-9_])"
PYTHON_SUFFIXES = {".py", ".pyw", ".pyx", ".pxd", ".pxi"}
VIRTUAL_ENVIRONMENT_MARKERS = ("pyvenv.cfg", "bin/activate", "Scripts/activate.bat")
CONFIGURATION_SUFFIXES = {
    "", ".cfg", ".conf", ".html", ".in", ".ini", ".json", ".md", ".rst", ".toml", ".txt", ".xml", ".yaml", ".yml", ".zcml",
}  # fmt: skip


@dataclass(frozen=True)
class Workspace:
    root: Path
    edited_file: Path


def is_identifier(name: str) -> bool:
    return re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) is not None and name not in KEYWORDS_OF_PYTHON_27.split()


def refuse_unusable_name(file: SourceFile, name: str) -> None:
    if not is_identifier(name):
        raise RefusalError("invalid-function-name", f"`{name}` is not a name that Python 2.7 allows.")
    if name.startswith("__") or PRIVATE_NAME_OF_A_CLASS.fullmatch(name):
        raise RefusalError("function-name-has-a-role", f"`{name}` is a special name, or a private name of a class.")
    if FOUND_BY_TEST_FRAMEWORKS.fullmatch(name) or name in FOUND_BY_IPYTHON:
        raise RefusalError("function-name-has-a-role", f"A framework looks up functions with names like `{name}`.")
    if name in {*BUILTINS_OF_PYTHON_27.split(), *BUILTINS_ELSEWHERE}:
        raise _taken(f"`{name}` is a builtin.")
    mention = _mention(_without_comments(file), name)
    if mention is not None:
        raise RefusalError(
            "function-name-taken", f"The file already has the name `{name}`.", file.position_of(mention), "Choose another name."
        )


def refuse_name_used_in_workspace(name: str, workspace: Workspace, python27: Python27) -> None:
    """Another file could import the name from the module, or set it there, or be a submodule that has it."""
    edited_file = workspace.edited_file
    module = edited_file.stem
    if module == "__init__":
        module = edited_file.parent.name
        for entry in edited_file.parent.iterdir():
            if entry.name.partition(".")[0] == name:
                raise _taken(f"The package may have a submodule `{name}`: {entry.name}.")
    path_of_name = re.compile(WORD_START + re.escape(module) + r"[.:]" + name + WORD_END)
    for path in files_of(workspace.root):
        if path == edited_file:
            continue
        data = path.read_bytes()
        text = data.decode("latin-1")
        if is_python(path, text):
            is_used = _mention(text, name) is not None and _mention(_code_of(data, text, python27), name) is not None
        else:
            is_used = path_of_name.search(text) is not None
        if is_used:
            raise _taken(f"{path.relative_to(workspace.root).as_posix()} has the name `{name}`.")


def _taken(message: str) -> RefusalError:
    return RefusalError("function-name-taken", message, None, "Choose another name.")


def _mention(text: str, name: str) -> int | None:
    match = re.search(WORD_START + name + WORD_END, text)
    return match.start() if match else None


def _without_comments(file: SourceFile) -> str:
    text = file.text
    for token in file.tokens:
        if token.kind == "COMMENT":
            text = text[: token.start] + " " * (token.end - token.start) + text[token.end :]
    return text


def _code_of(data: bytes, text: str, python27: Python27) -> str:
    [report] = python27.reports_on([data])
    return text if "error" in report else _without_comments(SourceFile(data, report))


def other_python_files(workspace: Workspace, mentions: re.Pattern[str], python27: Python27) -> list[tuple[str, str, Node | None]]:
    """The name, text and syntax tree of every other Python file whose text matches; no tree if 2.7 cannot compile it."""
    found = []
    for path in files_of(workspace.root):
        if path != workspace.edited_file:
            data = path.read_bytes()
            text = data.decode("latin-1")
            if is_python(path, text) and mentions.search(text):
                found.append((path.relative_to(workspace.root).as_posix(), text, data))
    reports = python27.reports_on([data for _, _, data in found]) if found else []
    return [
        (name, text, None if "error" in report else Node(report["tree"]))
        for (name, text, _), report in zip(found, reports, strict=True)
    ]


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
