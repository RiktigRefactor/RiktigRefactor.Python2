"""`explain-refusal`, and that every code has an explanation and is in docs/refusal-codes.md."""

import json
import os
import re
from pathlib import Path

import pytest
from approvaltests import verify
from approvaltests.core.options import Options

from riktigrefactor_py2.cli import main
from riktigrefactor_py2.explanations import EXPLANATIONS

ROOT = Path(__file__).parents[2]
QUOTED_CODE = re.compile(r'"([a-z0-9]+(?:-[a-z0-9]+)+)"')
FILES_THAT_ONLY_MENTION_CODES = {"explanations.py", "tool_descriptions.py"}
NOT_CODES = {
    "2025-11-25",
    "2026-07-28",
    "explain-refusal",
    "extract-iife",
    "extract-method",
    "extract-variable",
    "riktig-py2",
    "utf-8",
    "latin-1",
    "iso8859-1",
    "declared-global",
    "site-packages",
    "dist-packages",
}


def test_every_code_has_an_explanation() -> None:
    sources = [path for path in (ROOT / "tool" / "src").rglob("*.py") if path.name not in FILES_THAT_ONLY_MENTION_CODES]
    used = {code for source in sources for code in QUOTED_CODE.findall(source.read_text(encoding="utf-8"))}
    assert set(EXPLANATIONS) == used - NOT_CODES


def test_the_documentation_has_the_meanings() -> None:
    """`RIKTIG_WRITE_EXPECTED=1` writes them."""
    path = ROOT / "docs" / "refusal-codes.md"
    documentation = path.read_text(encoding="utf-8")
    table = "".join(f"| `{code}` | {explanation.meaning} |\n" for code, explanation in sorted(EXPLANATIONS.items()))
    header_end = documentation.index("|---|---|\n") + len("|---|---|\n")
    expected = documentation[:header_end] + table
    if os.environ.get("RIKTIG_WRITE_EXPECTED") == "1":
        path.write_text(expected, encoding="utf-8", newline="\n")
        documentation = expected
    assert documentation == expected


@pytest.mark.parametrize("code", sorted(EXPLANATIONS))
def test_an_explanation_has_sentences_and_next_steps(code: str) -> None:
    explanation = EXPLANATIONS[code]
    assert explanation.next_steps
    assert all(text.endswith((".", "`")) for text in (explanation.meaning, *explanation.next_steps))


def test_explain_refusal(capsys: pytest.CaptureFixture) -> None:
    """
    truth-test-count-changes

    An operand of a condition would be tested for truth twice, and testing it can run code.

    What to do:
    - Select one operand, or the whole statement.

    Example:

    if a and b:  # refused for `a and b`; select `a`, or the whole `if`
        run()
    """
    assert main(["explain-refusal", "truth-test-count-changes"]) == 0
    verify(capsys.readouterr().out, options=Options().inline())


def test_explain_refusal_as_json(capsys: pytest.CaptureFixture) -> None:
    assert main(["explain-refusal", "too-many-parameters", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "code": "too-many-parameters",
        "meaning": "The new function would need more than 255 arguments, which Python 2.7 does not allow.",
        "nextSteps": ["Select less."],
    }


def test_an_unknown_code_lists_the_codes(capsys: pytest.CaptureFixture) -> None:
    assert main(["explain-refusal", "no-such-code"]) == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "no-such-code" in output.err and "too-many-parameters" in output.err
