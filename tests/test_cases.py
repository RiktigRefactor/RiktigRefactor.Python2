"""Runs the cases under tests/cases (the specification's test-case-format.md) with CPython 2.7.

The selection may be in any file of input/; main.py is the program.
Every case of Extract IIFE also runs through Extract Method.
`RIKTIG_WRITE_EXPECTED=1` writes expected/ from the actual output; read it before keeping it.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from naive import naive_extract_iife, naive_extract_method, naive_extract_variable

from riktigrefactor_py2.extract_iife import extract_iife
from riktigrefactor_py2.extract_method import extract_method
from riktigrefactor_py2.extract_variable import extract_variable
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.markers import without_markers
from riktigrefactor_py2.protocol import Position, RefusalError
from riktigrefactor_py2.source_file import SourceFile, parsed
from riktigrefactor_py2.workspace import Workspace

CASES = Path(__file__).parent / "cases"
CITATION = re.compile(r"Python 2\.7 §\d+(\.\d+)* \S.*")
IIFE_CASES_THAT_EXTRACT_METHOD_REFUSES = {
    "expression/private-name-mangling": "private-name-in-class",
    "expression/two-spellings-of-a-private-name": "private-name-in-class",
    "statements/return-from-a-try-statement": "frame-inspection",
    "statements/later-except-clause-reads-its-own-exception": "frame-inspection",
    "statements/limitation-method-reads-a-handled-exception": "frame-inspection",
    "statements/string-that-is-not-the-docstring": "docstring-in-selection",
    "expression/star-import-in-the-file": "star-import",
    "expression/frames-read-by-code-that-the-selection-does-not-call": "frame-inspection",
    "expression/limitation-frames-read-by-a-method": "frame-inspection",
    "expression/eval-elsewhere-in-the-function": "dynamic-access-possible",
    "statements/locals-in-an-outer-function": "dynamic-access-possible",
}


class Case:
    """An input program, copied to a workspace where it can run."""

    def __init__(self, directory: Path, workspace: Path, python27: Python27):
        self.metadata = json.loads((directory / "case.json").read_text(encoding="utf-8"))
        self.expected_path = directory / "expected"
        self.workspace = workspace
        self.python27 = python27
        shutil.copytree(directory / "input", workspace)
        self.path, self.file, self.selection = self._selected_file()
        self.path.write_bytes(self.file.data)

    def _selected_file(self) -> tuple[Path, SourceFile, tuple[Position, Position]]:
        for path in sorted(self.workspace.rglob("*.py")):
            file, selection = without_markers(parsed(self.python27, path.read_bytes()), self.python27)
            if selection:
                return path, file, selection
        raise AssertionError("the input has no selection marker")

    def run(self, edited: bytes | None = None) -> subprocess.CompletedProcess:
        if edited is not None:
            self.path.write_bytes(edited)
        command = [self.python27.path, "-E", "-s", "-B", "main.py"]
        completed = subprocess.run(command, cwd=self.workspace, capture_output=True, timeout=60)
        self.path.write_bytes(self.file.data)
        return completed

    def check_input(self) -> bytes:
        before = self.run()
        assert before.returncode == 0, f"the input program fails (a bad test):\n{before.stderr.decode()}"
        return before.stdout

    def check_naive_fails(self, naive: Callable[[], bytes]) -> None:
        if self.metadata.get("naiveShouldFail"):
            assert self.run(naive()).returncode != 0, "the naive implementation passes, so this case proves nothing"

    def check_behavior(self, result: bytes, output_before: bytes) -> None:
        after = self.run(result)
        assert after.returncode == 0, f"the refactored program fails (a correctness bug):\n{after.stderr.decode()}"
        assert after.stdout == output_before

    def check_expected(self, result: bytes) -> None:
        path = self.expected_path / self.path.relative_to(self.workspace)
        if os.environ.get("RIKTIG_WRITE_EXPECTED") == "1":
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(result)
        assert result == path.read_bytes()

    def extract_iife(self) -> bytes:
        workspace = Workspace(self.workspace, self.path)
        return self.file.with_edits(extract_iife(self.file, *self.selection, workspace, self.python27))

    def extract_method(self, new_name: str) -> bytes:
        workspace = Workspace(self.workspace, self.path)
        return self.file.with_edits(extract_method(self.file, *self.selection, new_name, workspace, self.python27))

    def extract_variable(self, new_name: str) -> bytes:
        workspace = Workspace(self.workspace, self.path)
        return self.file.with_edits(extract_variable(self.file, *self.selection, new_name, workspace, self.python27))


def cases_of(refactoring: str) -> list:
    directories = sorted(path.parent for path in (CASES / refactoring).rglob("case.json"))
    return [pytest.param(path, id=path.relative_to(CASES / refactoring).as_posix()) for path in directories]


@pytest.mark.parametrize("directory", cases_of("."))
def test_cites_the_language_reference(directory: Path) -> None:
    metadata = json.loads((directory / "case.json").read_text(encoding="utf-8"))
    assert metadata["spec"] and all(CITATION.fullmatch(citation) for citation in metadata["spec"])
    assert ("refuse" in metadata) != (directory / "expected").exists()


@pytest.mark.parametrize("directory", cases_of("extract-iife"))
def test_extract_iife(directory: Path, tmp_path: Path, python27: Python27) -> None:
    case = Case(directory, tmp_path / "workspace", python27)
    output = case.check_input()
    case.check_naive_fails(lambda: naive_extract_iife(case.file, *case.selection, python27))
    if "refuse" in case.metadata:
        with pytest.raises(RefusalError) as refusal:
            case.extract_iife()
        assert refusal.value.code == case.metadata["refuse"], refusal.value.message
        return
    result = case.extract_iife()
    case.check_behavior(result, output)
    case.check_expected(result)


@pytest.mark.parametrize("directory", cases_of("extract-method"))
def test_extract_method(directory: Path, tmp_path: Path, python27: Python27) -> None:
    case = Case(directory, tmp_path / "workspace", python27)
    new_name = case.metadata["options"]["newName"]
    output = case.check_input()
    case.check_naive_fails(lambda: naive_extract_method(case.file, *case.selection, new_name, python27))
    if "refuse" in case.metadata:
        with pytest.raises(RefusalError) as refusal:
            case.extract_method(new_name)
        assert refusal.value.code == case.metadata["refuse"], refusal.value.message
        return
    result = case.extract_method(new_name)
    case.check_behavior(result, output)
    case.check_expected(result)


@pytest.mark.parametrize("directory", cases_of("extract-variable"))
def test_extract_variable(directory: Path, tmp_path: Path, python27: Python27) -> None:
    case = Case(directory, tmp_path / "workspace", python27)
    new_name = case.metadata["options"]["newName"]
    output = case.check_input()
    case.check_naive_fails(lambda: naive_extract_variable(case.file, *case.selection, new_name, python27))
    if "refuse" in case.metadata:
        with pytest.raises(RefusalError) as refusal:
            case.extract_variable(new_name)
        assert refusal.value.code == case.metadata["refuse"], refusal.value.message
        return
    result = case.extract_variable(new_name)
    case.check_behavior(result, output)
    case.check_expected(result)


@pytest.mark.parametrize("directory", cases_of("extract-iife"))
def test_extract_method_on_extract_iife_cases(directory: Path, tmp_path: Path, python27: Python27) -> None:
    case = Case(directory, tmp_path / "workspace", python27)
    name = directory.relative_to(CASES / "extract-iife").as_posix()
    refusal_code = case.metadata.get("refuse", IIFE_CASES_THAT_EXTRACT_METHOD_REFUSES.get(name))
    if refusal_code:
        with pytest.raises(RefusalError) as refusal:
            case.extract_method("moved_code")
        assert refusal.value.code == refusal_code, refusal.value.message
        return
    case.check_behavior(case.extract_method("moved_code"), case.check_input())
