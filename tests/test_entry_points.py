"""The `run` script as a user starts it: `run.cmd` from CMD on Windows, `run` elsewhere."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

RUN = Path(__file__).parent.parent / ("run.cmd" if os.name == "nt" else "run")


def test_run_passes_arguments_and_bytes_through_unchanged(tmp_path: Path) -> None:
    """`^` is special in CMD, and Windows changes line breaks and encodings of text that is printed."""
    source = b"# coding: utf-8\r\ndef both(price, qty):\r\n    return price ^ qty  # \xc5\x82\r\n"
    (tmp_path / "order.py").write_bytes(source)
    options = ["--file", "order.py", "--selection-pattern", r"return (price \^ qty)"]

    completed = subprocess.run([RUN, "extract-iife", *options], cwd=tmp_path, capture_output=True)

    assert completed.returncode == 0, completed.stderr.decode("utf-8", "replace")
    assert completed.stdout == (
        b"--- a/order.py\n"
        b"+++ b/order.py\n"
        b"@@ -1,3 +1,3 @@\n"
        b" # coding: utf-8\r\n"
        b" def both(price, qty):\r\n"
        b"-    return price ^ qty  # \xc5\x82\r\n"
        b"+    return (lambda price, qty: price ^ qty)(price, qty)  # \xc5\x82\r\n"
    )
