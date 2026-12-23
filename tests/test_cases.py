"""Runs the cases under tests/cases (the specification's test-case-format.md) with CPython 2.7.

`RIKTIG_WRITE_EXPECTED=1` writes expected/ from the actual output; read it before keeping it.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest
from naive import naive_extract_iife

from riktigrefactor_py2.extract_iife import extract_iife
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.markers import without_markers
from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import parsed

CASES = Path(__file__).parent / "cases" / "extract-iife"
CITATION = re.compile(r"Python 2\.7 §\d+(\.\d+)* \S.*")


def case_directories() -> list[Path]:
    return sorted(path.parent for path in CASES.rglob("case.json"))


def run_program(program: bytes, directory: Path, python27: Python27) -> subprocess.CompletedProcess:
    directory.mkdir(exist_ok=True)
    (directory / "main.py").write_bytes(program)
    return subprocess.run([python27.path, "-E", "-s", "-B", "main.py"], cwd=directory, capture_output=True, timeout=60)


@pytest.mark.parametrize("case", case_directories(), ids=lambda case: case.relative_to(CASES).as_posix())
def test_case(case: Path, tmp_path: Path, python27: Python27) -> None:
    metadata = json.loads((case / "case.json").read_text(encoding="utf-8"))
    assert metadata["spec"] and all(CITATION.fullmatch(citation) for citation in metadata["spec"])
    marked_file = parsed(python27, (case / "input" / "main.py").read_bytes())
    file, selection = without_markers(marked_file, python27)
    assert selection, "the input has no selection marker"

    before = run_program(file.data, tmp_path, python27)
    assert before.returncode == 0, f"the input program fails (a bad test):\n{before.stderr.decode()}"

    if metadata.get("naiveShouldFail"):
        naive = run_program(naive_extract_iife(file, *selection, python27), tmp_path, python27)
        assert naive.returncode != 0, "the naive implementation passes, so this case proves nothing"

    expected_path = case / "expected" / "main.py"
    if "refuse" in metadata:
        assert not expected_path.exists()
        with pytest.raises(RefusalError) as refusal:
            extract_iife(file, *selection, python27)
        assert refusal.value.code == metadata["refuse"], refusal.value.message
        return

    edit = extract_iife(file, *selection, python27)
    result = file.with_replacement(file.offset_of(edit.start), file.offset_of(edit.end), edit.new_text)
    after = run_program(result, tmp_path, python27)
    assert after.returncode == 0, f"the refactored program fails (a correctness bug):\n{after.stderr.decode()}"
    assert after.stdout == before.stdout
    if os.environ.get("RIKTIG_WRITE_EXPECTED") == "1":
        expected_path.parent.mkdir(exist_ok=True)
        expected_path.write_bytes(result)
    assert result == expected_path.read_bytes()
