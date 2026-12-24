"""Refuses code whose behavior depends on which function runs it, or that the analysis cannot see through."""

from __future__ import annotations

from riktigrefactor_py2.dynamic_access import (
    RUNS_CODE,
    SEES_ITS_CALLER,
    DynamicAccess,
    ImportedNames,
    Use,
    builtin_read_by,
    dynamic_access_elsewhere,
    dynamic_access_in,
)
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.reached_code import ReachedCode
from riktigrefactor_py2.source_file import TRIVIA, SourceFile
from riktigrefactor_py2.syntax_tree import FUNCTION_SCOPES, Node, scope_of
from riktigrefactor_py2.workspace import Workspace


class ProgramAccess:
    """What the edited file and the other Python files of the workspace can reach by its spelling."""

    def __init__(self, file: SourceFile, workspace: Workspace, python27: Python27):
        self.file = file
        self.workspace = workspace
        self.python27 = python27
        self.here = dynamic_access_in(file.tree)
        self.reached_code = ReachedCode(file.tree, workspace, python27)

    def everywhere(self) -> list[tuple[str | None, DynamicAccess]]:
        """By the name of the file, which is None for the edited file."""
        return [(None, self.here), *dynamic_access_elsewhere(self.workspace, self.python27)]

    def reached_from_function_around(self, selected: Node) -> list[DynamicAccess]:
        """Of the outermost function around the selection, and of each function or class that it leads to by name."""
        codes = self.reached_code.reached_from([outermost_function_around(selected)])
        return [self.workspace.once(("dynamic access", code), lambda code=code: self._access_in(code)) for code in codes]

    def _access_in(self, code: Node) -> DynamicAccess:
        return dynamic_access_in(code, self.reached_code.imports_around(code))

    def refusal(self, name: str | None, use: Use, consequence: str) -> RefusalError:
        position = self.file.start_of(use.node) if name is None else None
        return RefusalError(use.code, f"{name or 'The file'} {use.description}; {consequence}.", position)

    def refusal_of_reached(self, use: Use, selected: Node, consequence: str) -> RefusalError:
        """At the use when it is in the edited file, and otherwise at the selection."""
        is_here = use.node is not None and self.file.tree in use.node.ancestors()
        message = f"The function around the selection, or code that it names, {use.description}; {consequence}."
        return RefusalError(use.code, message, self.file.start_of(use.node if is_here else selected))


def refuse_mixed_indentation(file: SourceFile) -> None:
    characters: set[str] = set()
    starts_line = True
    for token in file.tokens:
        if token.kind == "NEWLINE":
            starts_line = True
        elif starts_line and token.kind not in TRIVIA:
            starts_line = False
            line_start = file.line_starts[file.line_of(token.start) - 1]
            characters |= set(file.text[line_start : token.start])
            if characters - {" "} and characters != {"\t"}:
                raise RefusalError(
                    "mixed-indentation", "The file is indented with both tabs and spaces.", file.position_of(token.start)
                )


def refuse_builtins_as_values(program: ProgramAccess) -> None:
    for name, access in program.everywhere():
        for use in access.sees_its_caller:
            raise program.refusal(name, use, "it can read local variables by name")


def refuse_frames_everywhere(program: ProgramAccess) -> None:
    for name, access in program.everywhere():
        for use in access.gives_frames:
            raise program.refusal(name, use, "it could see the new name")


def refuse_frames_reached_from_function_around(program: ProgramAccess, selected: Node) -> None:
    for access in program.reached_from_function_around(selected):
        for use in access.gives_frames:
            raise program.refusal_of_reached(use, selected, "it could see the new name")


def refuse_frame_inspection_reached_from(program: ProgramAccess, selected: list[Node]) -> None:
    if not program.reached_code.any_file_mentions("f_locals", program.file.text):
        return
    for code in program.reached_code.reached_from(selected):
        if any(node.kind == "Attribute" and node["attr"] == "f_locals" for node in code.walk()):
            raise RefusalError(
                "frame-inspection",
                "The selection can call code that reads `f_locals`, which would see the variables of the new function instead.",
                program.file.start_of(selected[0]),
            )


def refuse_names_added_at_run_time(file: SourceFile, node: Node) -> None:
    """In CPython 2.7, `exec` and `import *` can add local variables, so a name in the function may not be a global."""
    for inner in outermost_function_around(node).walk():
        if inner.kind == "Exec":
            raise _refusal(file, inner, "exec-in-function", "exec", "is used in the function")
        if inner.kind == "ImportFrom" and any(alias["name"] == "*" for alias in inner["names"]):
            raise RefusalError(
                "star-import",
                "The function has `import *`, which can make any name a local variable.",
                file.start_of(inner),
                "Import the names one by one.",
            )


def outermost_function_around(node: Node) -> Node:
    """The node itself when no function is around it."""
    return next((function for function in reversed([node, *node.ancestors()]) if function.kind in FUNCTION_SCOPES), node)


def refuse_builtins_that_read_scopes(file: SourceFile, nodes: list[Node], builtins: dict[str, str], where: str) -> None:
    """Whatever their arguments are."""
    imports = ImportedNames(file.tree)
    for root in nodes:
        for node in root.walk():
            name = builtin_read_by(node, imports)
            if name in builtins:
                raise _refusal(file, node, builtins[name], name, f"is used in the {where}")


def refuse_code_that_lists(file: SourceFile, function: Node) -> None:
    """Refuses code that would see a new variable of the function."""
    imports = ImportedNames(file.tree)
    for node in function.walk():
        name = builtin_read_by(node, imports)
        is_call = node.parent.kind == "Call" and node.parent["func"] is node
        lists_here = name in {"locals", "vars"} or (name == "dir" and is_call and not node.parent["args"])
        if name in {*RUNS_CODE, "compile"} or (lists_here and scope_of(node) is function):
            raise _refusal(file, node, SEES_ITS_CALLER.get(name, "eval-in-function"), name, "is used in the function")


def _refusal(file: SourceFile, node: Node, code: str, builtin: str, problem: str) -> RefusalError:
    return RefusalError(code, f"`{builtin}` {problem}; it can read or change variables by name.", file.start_of(node))
