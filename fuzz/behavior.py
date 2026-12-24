"""Refactors random places in random Python 2.7 programs, and compares what the programs do before and after.

    RIKTIG_PYTHON2=... PYTHONPATH=src python3 fuzz/behavior.py --programs 200 --seed 1

Every operation of a program is logged, so another order, count, value, or exception shows.
A program must not show the order of a dict whose keys are hashed by address, because that differs between runs.
It prints the programs whose behavior changed, how many places were refactored, and the refusal codes.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import tempfile
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

from riktigrefactor_py2.extract_iife import extract_iife
from riktigrefactor_py2.extract_method import extract_method
from riktigrefactor_py2.extract_variable import extract_variable
from riktigrefactor_py2.function_body_syntax import ALLOWED_STATEMENTS
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import Position, RefusalError, TextEdit
from riktigrefactor_py2.source_file import SourceFile, Token, parsed
from riktigrefactor_py2.syntax_tree import Node
from riktigrefactor_py2.workspace import Workspace

PRELUDE = """\
import sys
G = 7
LOG = []
def t(*values):
    LOG.append(repr(values))
    if len(LOG) > 400 or len(LOG[-1]) > 2000: raise SystemExit
    return values[-1] if values else None
def boom(value):
    LOG.append("boom")
    if len(LOG) % 4 == 0: raise ValueError(value)
    return value
def seen():
    LOG.append(repr(sys.exc_info()[:2]))
    return 1
def call(function, *arguments):
    try: return function(*arguments)
    except (TypeError, IndexError): return 0
def call_at_once(function):
    call(function, None, 1, (2, 3))
    return function
KEPT = []
def keep(function):
    KEPT.append(function)
def bump():
    global G
    G = LOG.append("bump") or G + 1
    return G
def h(value):
    return t("h", value)
def swap():
    global h
    h = lambda value: t("swapped", value)
class Output(object):
    def write(self, text): LOG.append(text)
OUT = Output()
def run_kept():
    for function in KEPT[-4:]:
        try: t("kept", function())
        except (NameError, StopIteration) as error: t(str(error))
class N(object):
    def __init__(self, value): self.value = value
    def __nonzero__(self): LOG.append("test"); return bool(self.value % 2)
    def __add__(self, other): LOG.append("add"); return N(self.value + 1)
    __radd__ = __add__
    def __iter__(self): return iter((self.value,))
    def __iadd__(self, other): LOG.append("iadd"); self.value += 1; return self
    def __lt__(self, other): LOG.append("lt"); return N(self.value)
    def __hash__(self): LOG.append("hash"); return 1
    def __repr__(self): return "N%d" % self.value
class Manager(object):
    def __init__(self, swallow): self.swallow = swallow
    def __enter__(self): LOG.append("enter"); return self.swallow
    def __exit__(self, *exception): LOG.append("exit"); return self.swallow
"""

FRAMES_REFUSE = {"extract-method", "extract-variable"}
"""They refuse a function that names `seen`, which uses `sys.exc_info`, so in their programs it must do without."""
PRELUDE_WITHOUT_FRAMES = PRELUDE.replace("sys.exc_info()[:2]", "0")

RUNNER = """
import json, resource, sys
resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
def outcome(source):
    scope = {"__name__": "program"}
    try:
        exec compile(source, "program", "exec", 0, 1) in scope
        end = "done"
    except SystemExit:
        end = "too long"
    except Exception as error:
        end = "%s: %s" % (type(error).__name__, error)
    sys.exc_clear()
    return [scope.get("LOG"), end]
json.dump([outcome(source.encode("utf-8")) for source in json.load(sys.stdin)], sys.stdout)
"""


STATEMENTS = (ALLOWED_STATEMENTS - {"alias", "ExceptHandler"}) | {"FunctionDef", "Return", "Break", "Continue"}
ADDRESS = re.compile(r" at 0x[0-9a-f]+")


class ProgramWriter:
    def __init__(self, seed: int):
        self.random = random.Random(seed)
        self.private = self.choose("__p", "p")
        self.variables = ("a", "b", "c", "d", self.private)

    def program(self, prelude: str) -> str:
        lines = [prelude, self.choose("class K:", "class K(object):")]
        if self.random.random() < 0.3:
            lines.append("    @call_at_once")
        lines.append("    def m0(self, a, (b, c)):")
        if self.random.random() < 0.9:
            lines.append(f"        d = N(4); {self.private} = 5")
        lines += (
            self.block(2, 3, in_loop=False)
            + self.block(2, 3, in_loop=False)
            + ["        run_kept()", "        return t(a, b, c, seen())"]
        )
        lines.append("for value in (0, 1, N(1)):\n    try: t(K().m0(value, (N(2), 3)))")
        lines.append("    except StandardError as error: t(type(error), str(error))")
        return "\n".join(lines) + "\n"

    def choose(self, *options: str) -> str:
        return self.random.choice(options)

    def variable(self) -> str:
        return self.random.choice(self.variables)

    def value(self, depth: int = 2) -> str:
        v, w = self.variable(), self.variable()
        if depth == 0:
            return self.choose(v, w, "G", "1", "N(1)")
        x, y = self.value(depth - 1), self.value(depth - 1)
        return self.choose(
            v, v, f"t({x})", f"t({x}, {y})", f"({x} and {y})", f"({x} or {y})", f"(not {x})",
            f"({x} if {y} else {v})", f"(N(1) + {x})", f"(N(2) < {x} < {y})", f"boom({x})", "seen()", f"call(lambda: {x})",
            f"call(lambda {v}: {x}, {y})", f"[t({v}, {w}) for {v} in (1, 2)]", f"list(t({w}, {v}) for {v} in (1, {x}))",
            f"{{{v}: {w} for {v} in (1, 2)}}", f"({x}, {y})[0]", f"`{x}`", "self.m0", f"len({{t({w}) for {v} in (1, 2)}})",
            f"len({{{x}: {y}, {v}: {w}}})", f"{{1: {x}, 2: {y}}}", "bump()", f"h({x})", "swap()", f"t(*({x}, {y}))",
            f"dict(a={x}, *({v},)[:0], **{{'b': {y}}})", f"(lambda {v}={x}: {v})", f"({x}, {y})[{v}:{w}]",
        )  # fmt: skip

    def block(self, indentation: int, depth: int, *, in_loop: bool) -> list[str]:
        return [line for _ in range(self.random.randint(1, 4)) for line in self.statement(indentation, depth, in_loop)]

    def statement(self, indentation: int, depth: int, in_loop: bool) -> list[str]:
        tab = "    " * indentation
        v, w, x, y = self.variable(), self.variable(), self.value(), self.value(1)
        simple = [
            f"{v} = {x}", f"{v} = {x}", f"{v} += N(1)", f"{v}, {w} = {x}, {y}", f"{v} = {w} = {x}", f"t({x})",
            f"keep(lambda: {w})", f"keep(lambda: t({w}, {v}))", f"keep((t({w}) for {v} in (1, 2)).next)", "run_kept()",
            f"t({v}, {w})", f"{v} = boom({w})", "import os as " + v, "seen()", "'text'",
            f"print >>OUT, {x}, {y}", f"{v} += {x}", f"{v} = {x}, {y}",
        ]  # fmt: skip
        if self.random.random() < 0.05:
            leave = self.choose(f"del {v}", "raise", f"raise ValueError({v})", f"return {v}", f"assert {v}")
            return [f"{tab}if t({x}):", f"{tab}    {leave}"]
        if in_loop:
            simple.append(self.choose("break", "continue"))
        if depth == 0 or self.random.random() < 0.55:
            return [tab + self.random.choice(simple)]

        def block(loop: bool = in_loop) -> list[str]:
            return self.block(indentation + 1, depth - 1, in_loop=loop)

        kind = self.random.randrange(8)
        if kind == 0:
            return [f"{tab}if {x}:", *block(), f"{tab}else:", *block()]
        if kind == 1:
            return [f"{tab}if {x}:", *block()]
        if kind == 2:
            return [f"{tab}for {v} in (1, {x}):", *block(True), f"{tab}else:", *block()]
        if kind == 3:
            return [f"{tab}while t({x}):", *block(True), *([f"{tab}    break"] if self.random.random() < 0.7 else [])]
        if kind == 4:
            return [f"{tab}try:", *block(), f"{tab}except ValueError, {v}:", *block()]
        if kind == 5:
            return [f"{tab}try:", *block(), f"{tab}finally:", *block()]
        if kind == 6:
            return [f"{tab}with Manager({self.choose('0', '1', f't({v})')}) as {v}:", *block()]
        return [f"{tab}def {v}({w}=1):", *block(False), f"{tab}keep({v})"]


def places(file: SourceFile, chosen: random.Random, count: int) -> list[tuple[int, int]]:
    """Runs of statements, and names, bracketed expressions, and calls."""
    first_line = file.line_of(file.text.index("class K")) + 1
    runs = []
    for node in file.tree.walk():
        for block in node.fields.values():
            if isinstance(block, list) and block and all(isinstance(item, Node) for item in block):
                runs += _runs_of_lines(file, block, first_line)
    tokens = [
        token for token in file.tokens if token.kind in {"NAME", "NUMBER", "OP"} and file.line_of(token.start) >= first_line
    ]
    expressions = []
    for index, token in enumerate(tokens):
        end = _end_of_brackets(file, tokens, index)
        if end is not None:
            expressions.append((token.start, end))
            if tokens[index - 1].kind == "NAME" and tokens[index - 1].end == token.start:
                expressions.append((tokens[index - 1].start, end))
        elif token.kind == "NUMBER" or (token.kind == "NAME" and token.end - token.start < 4):
            expressions.append((token.start, token.end))
    return chosen.choices(runs, k=count) + chosen.choices(expressions, k=count)


def _runs_of_lines(file: SourceFile, block: list[Node], first_line: int) -> list[tuple[int, int]]:
    if block[0].kind not in STATEMENTS or block[0].line < first_line:
        return []
    last_line = max(node.line for node in block[-1].walk() if node.line)
    line_after = [statement.line for statement in block[1:]] + [last_line + 1]
    return [
        (file.line_starts[block[first].line - 1], file.line_starts[line_after[last] - 1])
        for first in range(len(block))
        for last in range(first, len(block))
        if line_after[last] <= len(file.line_starts)
    ]


def _end_of_brackets(file: SourceFile, tokens: list[Token], index: int) -> int | None:
    depth = 0
    for token in tokens[index:]:
        text = file.text[token.start : token.end]
        depth += (text in {"(", "[", "{"}) - (text in {")", "]", "}"})
        if depth <= 0:
            return token.end if text in {")", "]", "}"} and token is not tokens[index] else None
    return None


def in_empty_workspace(refactor: Callable[..., list[TextEdit]]) -> Callable[..., list[TextEdit]]:
    def refactor_program(file: SourceFile, start: Position, end: Position, python27: Python27) -> list[TextEdit]:
        with tempfile.TemporaryDirectory() as directory:
            return refactor(file, start, end, "moved", Workspace(Path(directory), Path(directory, "program.py")), python27)

    return refactor_program


REFACTORINGS = {
    "extract-iife": in_empty_workspace(
        lambda file, start, end, _, workspace, python27: extract_iife(file, start, end, workspace, python27)
    ),
    "extract-method": in_empty_workspace(extract_method),
    "extract-variable": in_empty_workspace(extract_variable),
}


def random_program(seed: int, prelude: str, python27: Python27) -> SourceFile:
    """Some of what the writer writes does not compile, such as `del` of a variable that an inner function uses."""
    writer = ProgramWriter(seed)
    while True:
        try:
            return parsed(python27, writer.program(prelude).encode())
        except RefusalError:
            continue


def check_program(seed: int, attempts: int, refactorings: list[str]) -> tuple[Counter, list[str]]:
    counts: Counter = Counter()
    changed = []
    for prelude in (PRELUDE, PRELUDE_WITHOUT_FRAMES):
        chosen = [name for name in refactorings if (name in FRAMES_REFUSE) == (prelude is PRELUDE_WITHOUT_FRAMES)]
        if chosen:
            some_counts, some_changed = check_program_with(prelude, seed, attempts, chosen)
            counts += some_counts
            changed += some_changed
    return counts, changed


def check_program_with(prelude: str, seed: int, attempts: int, refactorings: list[str]) -> tuple[Counter, list[str]]:
    python27 = Python27()
    counts: Counter = Counter()
    file = random_program(seed, prelude, python27)
    results = []
    for start, end in places(file, random.Random(seed), attempts):
        for refactoring in refactorings:
            try:
                edits = REFACTORINGS[refactoring](file, file.position_of(start), file.position_of(end), python27)
            except RefusalError as refusal:
                counts[f"{refactoring}: {refusal.code}"] += 1
                if refusal.code == "internal-verification-failed":
                    results.append(None)
                    print(f"seed {seed}: {refusal.message}\n{file.text[start:end]}\n")
                continue
            counts[f"{refactoring}: refactored"] += 1
            results.append(file.with_edits(edits).decode())
    programs = [file.text, *(result for result in results if result)]
    completed = subprocess.run([python27.path, "-c", RUNNER], input=json.dumps(programs).encode(), capture_output=True)
    if completed.returncode:
        return counts, [f"seed {seed}: the runner failed: {completed.stderr.decode()[-500:]}"]
    expected, *outcomes = json.loads(ADDRESS.sub("", completed.stdout.decode()))
    changed = [program for program, outcome in zip(programs[1:], outcomes, strict=True) if outcome != expected]
    return counts, [f"seed {seed}: behavior changed\n{program[len(prelude) :]}" for program in changed]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--programs", type=int, default=100)
    parser.add_argument("--attempts", type=int, default=20, help="places per program")
    parser.add_argument("--seed", type=int, default=0, help="the seed of the first program")
    parser.add_argument("--refactoring", choices=REFACTORINGS, action="append", help="only this one; can be repeated")
    options = parser.parse_args()
    totals: Counter = Counter()
    failures: list[str] = []
    seeds = range(options.seed, options.seed + options.programs)
    with ProcessPoolExecutor() as pool:
        for counts, changed in pool.map(
            check_program, seeds, repeat(options.attempts), repeat(options.refactoring or [*REFACTORINGS])
        ):
            totals += counts
            failures += changed
    print("\n".join(failures))
    print(f"{len(failures)} changed behavior;", dict(totals.most_common()))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
