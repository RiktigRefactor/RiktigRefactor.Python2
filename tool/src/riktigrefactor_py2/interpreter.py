"""Finds CPython 2.7.18, and has it report on source files (see python27/report.py)."""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from riktigrefactor_py2.protocol import RefusalError

ENVIRONMENT_VARIABLE = "RIKTIG_PYTHON2"
REPORT_SCRIPT = Path(__file__).parent / "python27" / "report.py"
REQUIRED_PYTHON = {"implementation": "CPython", "version": [2, 7, 18]}


class Python27:
    def __init__(self, path: str | None = None):
        self.path = path or os.environ.get(ENVIRONMENT_VARIABLE) or shutil.which("python2.7")
        if self.path is None:
            raise _not_usable(f"CPython 2.7.18 was not found. Give --python2 or set {ENVIRONMENT_VARIABLE}.")

    def reports_on(self, sources: list[bytes]) -> list[dict[str, Any]]:
        request = json.dumps({"sources": [base64.b64encode(source).decode("ascii") for source in sources]})
        command = [self.path, "-E", "-s", "-S", "-B", "-W", "ignore", str(REPORT_SCRIPT)]
        try:
            completed = subprocess.run(command, input=request.encode("ascii"), capture_output=True, check=False)
        except OSError as error:
            raise _not_usable(f"{self.path} cannot be run: {error.strerror}.") from error
        if completed.returncode != 0:
            last_line = completed.stderr.decode("utf-8", "replace").strip().rpartition("\n")[2]
            raise _not_usable(f"{self.path} could not report on the file: {last_line}")
        response = json.loads(completed.stdout)
        if response["python"] != REQUIRED_PYTHON:
            raise _not_usable(f"{self.path} is {response['python']}, and CPython 2.7.18 is needed.")
        return response["reports"]


def _not_usable(message: str) -> RefusalError:
    return RefusalError("python27-not-usable", message)
