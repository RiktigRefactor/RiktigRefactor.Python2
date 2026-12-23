import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
QUOTED_CODE = re.compile(r'"([a-z0-9]+(?:-[a-z0-9]+)+)"')
NOT_CODES = {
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


def test_every_refusal_code_is_documented() -> None:
    sources = (ROOT / "src").rglob("*.py")
    used = {code for source in sources for code in QUOTED_CODE.findall(source.read_text(encoding="utf-8"))}
    documentation = (ROOT / "docs" / "refusal-codes.md").read_text(encoding="utf-8")
    assert set(re.findall(r"^\| `([^`]+)` \|", documentation, re.MULTILINE)) == used - NOT_CODES
