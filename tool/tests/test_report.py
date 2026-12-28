"""What CPython 2.7 reports is checked against CPython 2.7: its scopes against its symbol table, on its own library."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from riktigrefactor_py2.interpreter import Python27

EXPECTED_ERRORS = {"file-not-parseable", "unsupported-encoding"}


def test_reports_on_the_standard_library(python27: Python27) -> None:
    location = subprocess.run([python27.path, "-c", "import os; print os.__file__"], capture_output=True, text=True, check=True)
    library = Path(os.path.dirname(location.stdout))
    sources = [path.read_bytes() for path in sorted(library.glob("*.py"))]
    assert len(sources) > 150
    errors = [report["error"] for report in python27.reports_on(sources) if "error" in report]
    assert errors == []
