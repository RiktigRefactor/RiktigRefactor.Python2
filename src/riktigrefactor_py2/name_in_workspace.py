"""Refuses a name for a new function of the module that code or data of the workspace may already mean by it."""

from __future__ import annotations

import re
import sys
from collections.abc import Iterator

from riktigrefactor_py2.dynamic_access import (
    ImportedNames,
    attribute_names_spelled_by,
    is_relative,
    may_be_the_same_module,
    module_of,
    string_value,
)
from riktigrefactor_py2.new_name import WORD_END, WORD_START, mention_of, name_taken, names_of_submodules
from riktigrefactor_py2.protocol import RefusalError
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import Node
from riktigrefactor_py2.unsafe_code import ProgramAccess
from riktigrefactor_py2.workspace import files_of, is_python


def refuse_name_used_in_workspace(name: str, program: ProgramAccess) -> None:
    """A name that another file has for something else, or that is a word of a text, is no problem."""
    workspace = program.workspace
    if name in names_of_submodules(workspace):
        raise name_taken(f"The package may have a submodule `{name}`.")
    _refuse_strings_of_the_file(name, program)
    mentions = [file for file in workspace.other_python_files() if mention_of(file.text, name) is not None]
    for file, tree in workspace.trees_of(mentions, program.python27):
        if tree is None:
            raise name_taken(f"{file.name} has the name `{name}`, and CPython 2.7 cannot compile it.")
        for node in tree.walk():
            if name in attribute_names_spelled_by(node) and any(
                access.gets_modules_by_name for _, access in program.everywhere()
            ):
                raise name_taken(f"{file.name} has the name `{name}`, and the program gets modules by their names.")
        if _reads_from_module(tree, workspace.edited_module, name) or _some_string_names_both(
            tree, workspace.edited_module, name
        ):
            raise name_taken(f"{file.name} uses the name `{name}` of the module.")
    _refuse_configuration_files(name, program)


def refuse_star_imports(name: str, program: ProgramAccess) -> None:
    """`import *` copies the names that a module has when it runs, in either direction."""
    file, workspace = program.file, program.workspace
    for node in _star_imports(file.tree):
        if not _is_known_to_lack(module_of(node), name, program):
            raise RefusalError(
                "star-import",
                f"The file has `import *`, which may bind `{name}` too: its module is not known to lack the name.",
                file.start_of(node),
                "Import the names one by one.",
            )
    importers = [
        other.name
        for other, tree in workspace.other_trees(re.compile(r"import\s*\*"), program.python27)
        for node in (_star_imports(tree) if tree is not None else ())
        if _may_import_from(node, workspace.edited_module)
    ]
    if importers and not _is_left_out_of_star_imports(name, program):
        raise RefusalError(
            "star-import",
            f"{importers[0]} has `import *` of the module, which would bind `{name}` there too.",
            None,
            "Choose a name that starts with an underscore, or one that `__all__` does not list.",
        )


def _refuse_strings_of_the_file(name: str, program: ProgramAccess) -> None:
    """Refuses a string that is code with the name, such as the name itself or a dotted path that ends with it."""
    file = program.file
    strings = [node for node in file.tree.walk() if node.kind == "Str" and mention_of(string_value(node), name) is not None]
    sources = [string_value(node).strip().encode("ascii", "replace") for node in strings]
    reports = program.python27.reports_on(sources) if sources else []
    for node, report in zip(strings, reports, strict=True):
        names_both = mention_of(string_value(node), program.workspace.edited_module[-1]) is not None
        if "error" not in report or names_both or ">>>" in string_value(node):
            raise RefusalError(
                "function-name-taken",
                f"A string of the file has the name `{name}`, and something may look it up.",
                file.start_of(node),
                "Choose another name.",
            )


def _refuse_configuration_files(name: str, program: ProgramAccess) -> None:
    workspace = program.workspace
    path_of_name = re.compile(WORD_START + re.escape(workspace.edited_module[-1]) + r"[.:]" + name + WORD_END)
    for path in files_of(workspace.root):
        text = path.read_bytes().decode("latin-1")
        if not is_python(path, text) and path_of_name.search(text) is not None:
            raise name_taken(f"{path.relative_to(workspace.root).as_posix()} has the name `{name}`.")


def _reads_from_module(tree: Node, module: tuple[str, ...], name: str) -> bool:
    imports = ImportedNames(tree)
    for node in tree.walk():
        if node.kind == "Attribute" and node["attr"] == name:
            path = imports.path_of(node["value"])
            if path is not None and may_be_the_same_module(module, tuple(path.split("."))):
                return True
        if node.kind == "ImportFrom" and any(alias["name"] == name for alias in node["names"]) and _may_import_from(node, module):
            return True
    return False


def _some_string_names_both(tree: Node, module: tuple[str, ...], name: str) -> bool:
    """As `mock.patch("order.total")` and pickled data do; a doctest needs only the name."""
    for node in tree.walk():
        if node.kind == "Str" and mention_of(string_value(node), name) is not None:
            text = string_value(node)
            if ">>>" in text or re.search(re.escape(module[-1]) + r"(?!\w)", text):
                return True
    return False


def _may_import_from(import_from: Node, module: tuple[str, ...]) -> bool:
    name = module_of(import_from)
    if not name:
        return is_relative(import_from)
    return may_be_the_same_module(module, tuple(name.split(".")))


def _star_imports(tree: Node) -> Iterator[Node]:
    for node in tree.walk():
        if node.kind == "ImportFrom" and any(alias["name"] == "*" for alias in node["names"]):
            yield node


def _is_known_to_lack(module_name: str, name: str, program: ProgramAccess) -> bool:
    """Whether the module is certainly one file of the workspace, whose text does not have the name."""
    parts = tuple(module_name.split("."))
    files = [file for file in program.workspace.other_python_files() if may_be_the_same_module(file.module, parts)]
    if not module_name or parts[0] in sys.stdlib_module_names or len(files) != 1:
        return False
    [(file, tree)] = program.workspace.trees_of(files, program.python27)
    has_submodule = any(other.module == (*file.module, name) for other in program.workspace.other_python_files())
    return tree is not None and mention_of(file.text, name) is None and not has_submodule and not any(_star_imports(tree))


def _is_left_out_of_star_imports(name: str, program: ProgramAccess) -> bool:
    """Without `__all__`, a star import leaves out names with an underscore; with a plain one, the names that it does not list."""
    file: SourceFile = program.file
    others = program.workspace.other_trees(re.compile(r"\b__all__\b"), program.python27)
    if any(tree is None or any("__all__" in _names_of(node) for node in tree.walk()) for _, tree in others):
        return False
    if mention_of(file.text, "__all__") is None:
        return name.startswith("_")
    assignments = [node for node in file.tree["body"] if node.kind == "Assign" and _is_dunder_all(node["targets"][0])]
    if len(re.findall(r"\b__all__\b", file.text)) != 1 or not assignments:
        return False
    value = assignments[0]["value"]
    is_plain = value.kind in {"List", "Tuple"} and all(element.kind == "Str" for element in value["elts"])
    return is_plain and name not in [string_value(element) for element in value["elts"]]


def _is_dunder_all(target: Node) -> bool:
    return target.kind == "Name" and target["id"] == "__all__"


def _names_of(node: Node) -> list[str]:
    """Not the `__all__` that another file assigns for itself."""
    return [node["name"]] if node.kind == "alias" else [node["attr"]] if node.kind == "Attribute" else []
