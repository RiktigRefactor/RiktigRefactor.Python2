"""Finds code that may use a variable by its spelling at run time, as RiktigRefactor.Python does for Python 3.

One file is analyzed at a time, whatever is refactored; `unsafe_code.py` and `stability.py` decide what refuses.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.syntax_tree import Node, owner_of, scope_of
from riktigrefactor_py2.workspace import Workspace

RUNS_CODE = {"eval": "eval-in-function", "execfile": "exec-in-function", "input": "eval-in-function"}
READS_LOCALS = {"locals": "locals-in-function", "vars": "vars-in-function", "dir": "vars-in-function"}
SEES_ITS_CALLER = RUNS_CODE | READS_LOCALS
READS_OWN_GLOBALS = {"globals", "locals", "vars"}
BUILTIN_MODULES = {"__builtin__", "__builtins__"}
SETS_BY_NAME = {"setattr", "delattr"}

ATTRIBUTES_GIVING_FRAMES = {
    "__closure__", "func_closure", "f_back", "f_locals", "gi_frame", "tb_frame", "tb_next",
    "_getframe", "currentframe", "_current_frames",
}  # fmt: skip
FUNCTIONS_GIVING_FRAMES = {
    "gc.get_objects", "gc.get_referents", "gc.get_referrers",
    "inspect.currentframe", "inspect.getargvalues", "inspect.getinnerframes", "inspect.getmembers",
    "inspect.getouterframes", "inspect.stack", "inspect.trace",
    "sys._current_frames", "sys._getframe", "sys.exc_info", "sys.exc_traceback", "sys.last_traceback",
    "sys.setprofile", "sys.settrace", "threading.setprofile", "threading.settrace",
}  # fmt: skip
ATTRIBUTES_GIVING_GLOBALS = {"f_globals", "func_globals", "__globals__"}
LISTS_A_NAMESPACE = {"__dict__", "vars", "dir", "getmembers"} | ATTRIBUTES_GIVING_GLOBALS
FUNCTIONS_GIVING_A_MODULE = {
    "importlib.import_module", "inspect.getmodule", "runpy.run_module", "runpy.run_path",
    "imp.load_source", "imp.load_module", "imp.load_compiled", "imp.load_dynamic", "imp.reload",
}  # fmt: skip
METHODS_GIVING_A_MODULE = {"load_module", "load_source", "run_module", "run_path", "locate", "safeimport", "importfile"}
REACHES_ANY_MODULE = {"f_globals", "f_locals", "f_back", "_getframe", "currentframe", "import_module"}

_WORDS = re.compile(
    r"\b(?:"
    + "|".join(
        sorted(
            {*SEES_ITS_CALLER, "exec", "compile", "globals", "__import__", "reload", "__main__", "modules", *SETS_BY_NAME}
            | ATTRIBUTES_GIVING_FRAMES
            | {name.rpartition(".")[2] for name in FUNCTIONS_GIVING_FRAMES | FUNCTIONS_GIVING_A_MODULE}
            | LISTS_A_NAMESPACE
            | METHODS_GIVING_A_MODULE
            | REACHES_ANY_MODULE
        )
    )
    + r")\b"
)

_NAMES_GIVING_FRAMES = ATTRIBUTES_GIVING_FRAMES | {"exc_info", "settrace", "setprofile", "getinnerframes", "getouterframes"}
_FRAME_WORDS = re.compile(rf"\b(?:{'|'.join(sorted(_NAMES_GIVING_FRAMES))})\b")
_GLOBALS_WORDS = re.compile(rf"\b(?:eval|exec|execfile|sys\.modules|{'|'.join(sorted(ATTRIBUTES_GIVING_GLOBALS))})\b")


@dataclass(frozen=True)
class Use:
    code: str
    description: str
    """After the name of the file, as in "uses `sys.modules`"."""
    node: Node | None
    """None in a file without a tree."""


@dataclass
class DynamicAccess:
    """What one file does; each list is in no particular order."""

    sees_its_caller: list[Use] = field(default_factory=list)
    """A builtin such as `eval` or `locals` used as a value, so any call may be a call of it."""
    gives_frames: list[Use] = field(default_factory=list)
    reaches_any_globals: list[Use] = field(default_factory=list)
    reaches_own_globals: list[Use] = field(default_factory=list)
    gets_modules_by_name: list[Use] = field(default_factory=list)
    sets_a_computed_name: list[Use] = field(default_factory=list)
    calls_setattr: bool = False
    lists_a_namespace: bool = False
    may_change_any_module: bool = False
    modules_used_as_values: set[tuple[str, ...]] = field(default_factory=set)
    set_on_modules: set[tuple[tuple[str, ...], str]] = field(default_factory=set)
    set_on_anything: set[str] = field(default_factory=set)
    text_without_a_tree: str = ""

    def uses_as_value(self, module: tuple[str, ...]) -> bool:
        if self.text_without_a_tree:
            return re.search(rf"\b{re.escape(module[-1])}\b", self.text_without_a_tree) is not None
        return any(may_be_the_same_module(module, used) for used in self.modules_used_as_values)

    def sets_on(self, module: tuple[str, ...], name: str) -> bool:
        return any(name == attribute and may_be_the_same_module(module, base) for base, attribute in self.set_on_modules)


def dynamic_access_elsewhere(workspace: Workspace, python27: Python27) -> Iterator[tuple[str, DynamicAccess]]:
    """Of every other Python file, by name; files that have nothing are left out."""
    module = re.escape(workspace.edited_module[-1])
    for file, tree in workspace.other_trees(re.compile(rf"{_WORDS.pattern}|\b{module}\b"), python27):
        yield (
            file.name,
            workspace.once(
                ("dynamic access", file.name),
                lambda file=file, tree=tree: dynamic_access_in_text(file.text) if tree is None else dynamic_access_in(tree),
            ),
        )


def may_be_the_same_module(one: tuple[str, ...], other: tuple[str, ...]) -> bool:
    """`shop.order` and `order` may be: an import can be relative, and any directory can be on the import path."""
    length = min(len(one), len(other))
    return one[-length:] == other[-length:]


def dynamic_access_in_text(text: str) -> DynamicAccess:
    """For a file that CPython 2.7 cannot compile, such as Cython: by its words, so it cannot tell a builtin used as a value."""
    found = DynamicAccess(
        text_without_a_tree=text,
        calls_setattr=re.search(r"\b(?:setattr|delattr)\b", text) is not None,
        set_on_anything=set(re.findall(r"\.(\w+)\s*=(?!=)", text)),
    )
    frames = _FRAME_WORDS.search(text)
    if frames:
        found.gives_frames.append(Use("frame-inspection", f"names `{frames[0]}`, and CPython 2.7 cannot compile it", None))
    globals_ = _GLOBALS_WORDS.search(text)
    if globals_:
        found.reaches_any_globals.append(
            Use("dynamic-access-possible", f"names `{globals_[0]}`, and CPython 2.7 cannot compile it", None)
        )
        found.may_change_any_module = True
    return found


def dynamic_access_in(code: Node, imports: ImportedNames | None = None) -> DynamicAccess:
    """Of a whole file, or with the imports of its file, of a part of one."""
    found = DynamicAccess()
    imports = imports or ImportedNames(code)
    for node in code.walk():
        _note_builtin(found, node, imports)
        _note_attribute_or_string(found, node)
        _note_module(found, node, imports)
        if node.kind == "ImportFrom" and not is_relative(node):
            for alias in node["names"]:
                _note_dotted_path(found, node, f"{module_of(node)}.{alias['name']}")
        elif node.kind in {"Name", "Attribute"}:
            path = imports.path_of(node)
            if path is not None:
                _note_dotted_path(found, node, path)
    return found


def _note_builtin(found: DynamicAccess, node: Node, imports: ImportedNames) -> None:
    if node.kind == "Exec":
        found.reaches_any_globals.append(Use("dynamic-access-possible", "uses `exec`", node))
        found.may_change_any_module = True
    name = builtin_read_by(node, imports)
    if name is None:
        return
    is_called = node.parent.kind == "Call" and node.parent["func"] is node
    if name in SEES_ITS_CALLER and not is_called:
        found.sees_its_caller.append(
            Use(SEES_ITS_CALLER[name], f"uses `{name}` as a value, so any call may be a call of it", node)
        )
    if name in {*RUNS_CODE, "compile"}:
        is_dropped = name == "compile" and is_called and node.parent.parent.kind == "Expr"
        if not is_dropped:
            found.reaches_any_globals.append(Use("dynamic-access-possible", f"uses `{name}`", node))
            found.may_change_any_module = True
    if name == "__import__":
        found.may_change_any_module = True
    if name in {"__import__", "reload"}:
        found.gets_modules_by_name.append(Use("dynamic-access-possible", f"uses `{name}`", node))
    is_dir_of_module = name == "dir" and scope_of(node).kind == "Module" and is_called and not node.parent["args"]
    if name in READS_OWN_GLOBALS or is_dir_of_module:
        found.reaches_own_globals.append(Use("dynamic-access-possible", f"uses `{name}`", node))
    if name in SETS_BY_NAME and is_called:
        found.calls_setattr = True
        arguments = node.parent["args"]
        is_on_self = bool(arguments) and arguments[0].kind == "Name" and arguments[0]["id"] in {"self", "cls"}
        if not is_on_self and (len(arguments) < 2 or arguments[1].kind != "Str"):
            found.sets_a_computed_name.append(Use("dynamic-access-possible", f"uses `{name}` with a computed name", node))


def _note_attribute_or_string(found: DynamicAccess, node: Node) -> None:
    names = attribute_names_spelled_by(node)
    for name in names:
        if name in ATTRIBUTES_GIVING_FRAMES:
            found.gives_frames.append(Use("frame-inspection", f"uses `{name}`, which can show the variables of a function", node))
        if name in ATTRIBUTES_GIVING_GLOBALS:
            found.reaches_any_globals.append(Use("dynamic-access-possible", f"uses `{name}`", node))
        if name in REACHES_ANY_MODULE:
            found.may_change_any_module = True
        if name in LISTS_A_NAMESPACE - {"vars", "dir", "getmembers"}:
            found.lists_a_namespace = True
    if node.kind == "Attribute" and node["attr"] in METHODS_GIVING_A_MODULE:
        found.gets_modules_by_name.append(Use("dynamic-access-possible", f"uses `{node['attr']}`", node))
    if _name_or_attribute(node) in LISTS_A_NAMESPACE:
        found.lists_a_namespace = True
    is_compared = node.parent is not None and node.parent.kind == "Compare" and node is not node.parent["left"]
    if node.kind == "Str" and string_value(node) == "__main__" and not is_compared:
        found.reaches_any_globals.append(Use("dynamic-access-possible", "names `__main__` in a string", node))


def _note_module(found: DynamicAccess, node: Node, imports: ImportedNames) -> None:
    if node.kind == "Attribute" and node["ctx"] != "Load":
        found.set_on_anything.add(node["attr"])
        path = imports.path_of(node["value"])
        if path is not None:
            found.set_on_modules.add((tuple(path.split(".")), node["attr"]))
    path = imports.path_of(node) if node.kind == "Name" and node["ctx"] == "Load" else None
    if path is not None:
        parent = node.parent
        is_base = parent.kind == "Attribute" and parent["attr"] != "__dict__"
        if not is_base:
            found.modules_used_as_values.add(tuple(path.split(".")))
        lists_module = parent.kind == "Call" and _name_or_attribute(parent["func"]) in {"vars", "dir"}
        if imports.is_certainly_a_module(node) and (
            (lists_module and node in parent["args"]) or (parent.kind == "Attribute" and parent["attr"] == "__dict__")
        ):
            found.reaches_any_globals.append(Use("dynamic-access-possible", "lists the names of a module", node))
    if node.kind == "alias":
        modules = [node["name"]] if node.parent.kind == "Import" else [module_of(node.parent)]
        if "__main__" in modules:
            found.reaches_any_globals.append(Use("dynamic-access-possible", "imports `__main__`", node.parent))
            found.may_change_any_module = True


def _note_dotted_path(found: DynamicAccess, node: Node, path: str) -> None:
    if path in FUNCTIONS_GIVING_FRAMES and _name_or_attribute(node) not in ATTRIBUTES_GIVING_FRAMES:
        found.gives_frames.append(Use("frame-inspection", f"uses `{path}`, which can show the variables of a function", node))
    if path == "sys.modules":
        found.reaches_any_globals.append(Use("dynamic-access-possible", "uses `sys.modules`", node))
        found.may_change_any_module = True
    if path in FUNCTIONS_GIVING_A_MODULE:
        found.gets_modules_by_name.append(Use("dynamic-access-possible", f"uses `{path}`", node))
        found.may_change_any_module |= path == "importlib.import_module"
    module, _, name = path.rpartition(".")
    if node.kind == "ImportFrom" and module in BUILTIN_MODULES and name in SEES_ITS_CALLER:
        found.sees_its_caller.append(
            Use(SEES_ITS_CALLER[name], f"imports `{name}` as a value, so any call may be a call of it", node)
        )


class ImportedNames:
    """The dotted path of each name that an import binds, by the scope that owns the name."""

    def __init__(self, tree: Node):
        self._paths: dict[tuple[str, Node | None], str] = {}
        self._names_of_modules: set[str] = set()
        self._bound_globals: set[str] = set()
        for node in tree.walk():
            if _binds_a_global(node):
                self._bound_globals.add(node["id"])
            if node.kind != "alias" or node["name"] == "*":
                continue
            key = node["id"], owner_of(node["variable"], scope_of(node))
            if node.parent.kind == "Import":
                self._paths[key] = node["name"] if node["asname"] else node["id"]
                self._names_of_modules.add(node["id"])
            else:
                module = module_of(node.parent)
                self._paths[key] = f"{module}.{node['name']}" if module else node["name"]
        self._names = {name for name, _ in self._paths}

    def path_of(self, node: Node) -> str | None:
        """The path of a name or attribute that an import gives, such as `sys.modules`."""
        if node.kind == "Name":
            if node["id"] not in self._names:
                return None
            return self._paths.get((node["id"], owner_of(node["variable"], scope_of(node))))
        if node.kind != "Attribute":
            return None
        owner = self.path_of(node["value"])
        return None if owner is None else f"{owner}.{node['attr']}"

    def may_read_the_builtin(self, name: Node) -> bool:
        """False when the module binds a global with the name, as `input = raw_input` does."""
        is_global = owner_of(name["variable"], scope_of(name)) is None
        return is_global and name["id"] not in self._bound_globals

    def path_of_global(self, name: str) -> str | None:
        return self._paths.get((name, None))

    def is_certainly_a_module(self, name: Node) -> bool:
        """False for what `from package import name` gives, which may be a module."""
        return name["id"] in self._names_of_modules and self.path_of(name) is not None


def _binds_a_global(node: Node) -> bool:
    is_binding = node.kind in {"FunctionDef", "ClassDef"} or (node.kind == "alias" and node["name"] != "*")
    is_store = node.kind == "Name" and node["ctx"] == "Store"
    return (is_binding or is_store) and owner_of(node["variable"], scope_of(node)) is None


def builtin_read_by(node: Node, imports: ImportedNames) -> str | None:
    """The builtin whose name the node reads, if it does, as in `eval` or `__builtin__.eval`."""
    if node.kind == "Name" and node["ctx"] == "Load":
        return node["id"] if imports.may_read_the_builtin(node) else None
    if node.kind == "Attribute" and node["value"].kind == "Name":
        base = node["value"]
        return node["attr"] if base["id"] in BUILTIN_MODULES or imports.path_of(base) in BUILTIN_MODULES else None
    return None


def attribute_names_spelled_by(node: Node) -> list[str]:
    """The attribute that `x.name` reads, and those that a string may name for `getattr` or `operator.attrgetter`."""
    if node.kind == "Attribute":
        return [node["attr"]]
    if node.kind == "Str":
        parts = string_value(node).split(".")
        return parts if all(re.fullmatch(r"[A-Za-z_]\w*", part, re.ASCII) for part in parts) else []
    return []


def _name_or_attribute(node: Node) -> str | None:
    return node.fields.get("id") if node.kind == "Name" else node.fields.get("attr")


def module_of(import_from: Node) -> str:
    """Empty for `from . import name`."""
    return ast.literal_eval(import_from["module"]) if import_from["module"] else ""


def is_relative(import_from: Node) -> bool:
    return bool(import_from["level"]) and ast.literal_eval(import_from["level"]) > 0


def string_value(node: Node) -> str:
    """CPython 2.7 reported the `repr` of the string, which reads the same in Python 3."""
    return ast.literal_eval(node["s"])
