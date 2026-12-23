"""Runs on CPython 2.7. Reads {"sources": [base64, ...]} from stdin and writes one report per source as JSON.

A report has the syntax tree, each scope's names as CPython's symbol table classifies them, and the tokens.
It compiles the sources and never runs them.
"""
import _ast
import _symtable
import base64
import codecs
import io
import json
import parser
import platform
import re
import symbol
import sys
import token
import tokenize

DO_NOT_INHERIT_FLAGS = 1
FILE_NAME = "<refactored>"
SCOPE_KINDS = {
    _symtable.LOCAL: "local",
    _symtable.CELL: "local",
    _symtable.FREE: "free",
    _symtable.GLOBAL_IMPLICIT: "global",
    _symtable.GLOBAL_EXPLICIT: "declared-global",
}
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
COMPREHENSIONS = {
    _ast.GeneratorExp: ("genexpr", ("elt",)),
    _ast.SetComp: ("setcomp", ("elt",)),
    _ast.DictComp: ("dictcomp", ("value", "key")),
}
FIELDS_IN_SYMBOL_TABLE_ORDER = {
    _ast.TryExcept: ("body", "orelse", "handlers"),
    _ast.ClassDef: ("bases", "decorator_list"),
}


class CannotReport(Exception):
    def __init__(self, code, message, line=1):
        Exception.__init__(self, message)
        self.code = code
        self.message = message
        self.line = line


def mangled(name, class_name):
    """The name that CPython uses for a private name in a class (Python/compile.c, _Py_Mangle)."""
    if class_name is None or not name.startswith("__") or name.endswith("__") or "." in name:
        return name
    class_name = class_name.lstrip("_")
    if not class_name:
        return name
    return "_" + class_name + name


def names_of(table):
    """How CPython looks up each name of a scope; temporary names such as "_[1]" are left out."""
    return {
        name: SCOPE_KINDS[(flags >> _symtable.SCOPE_OFF) & _symtable.SCOPE_MASK]
        for name, flags in table.symbols.items()
        if IDENTIFIER.match(name)
    }


class TreeWriter(object):
    """Turns the tree into JSON, and pairs each scope with its symbol table, visiting names in CPython's order."""

    def __init__(self):
        self.symbol_table = None
        self.class_name = None
        self.names_seen = None
        self.children = None
        self.declared_globals = set()

    def variable(self, spelling):
        name = mangled(spelling, self.class_name)
        self.names_seen.add(name)
        return name

    def module(self, tree, table):
        return self.in_scope(tree, table, None, lambda result: self.fields(tree, tree._fields, result))

    def in_scope(self, node, table, class_name, write_fields):
        outer = self.symbol_table, self.class_name, self.names_seen, self.children
        self.symbol_table, self.names_seen = table, set()
        self.children = list(table.children)
        if class_name is not None:
            self.class_name = class_name
        result = {"node": type(node).__name__}
        write_fields(result)
        self.check_every_name_was_seen()
        result["scope"] = names_of(table)
        self.symbol_table, self.class_name, self.names_seen, self.children = outer
        return result

    def check_every_name_was_seen(self):
        kinds = names_of(self.symbol_table)
        expected_unseen = set(name for name in kinds if kinds[name] == "free")
        if self.symbol_table.type == _symtable.TYPE_MODULE:
            expected_unseen |= self.declared_globals
        if self.children or self.names_seen - set(kinds) or set(kinds) - self.names_seen - expected_unseen:
            raise CannotReport(
                "unsupported-scoping",
                "The symbol table of CPython does not match the syntax tree.",
                self.symbol_table.lineno,
            )

    def next_table(self, node, name):
        if self.children:
            table = self.children.pop(0)
            if table.name == name and table.lineno == (0 if type(node) in COMPREHENSIONS else node.lineno):
                return table
        raise CannotReport("unsupported-scoping", "The scopes of CPython do not match the syntax tree.", node.lineno)

    def fields(self, node, names, result):
        for name in names:
            value = getattr(node, name)
            result[name] = type(value).__name__ if name == "ctx" else self.value(value)

    def value(self, value):
        if isinstance(value, list):
            return [self.value(item) for item in value]
        if isinstance(value, _ast.AST):
            return self.node(value)
        if value is None or isinstance(value, bool):
            return value
        return {"constant": repr(value)}

    def node(self, node):
        result = {"node": type(node).__name__}
        if isinstance(node, _ast.Name):
            result.update(id=node.id, variable=self.variable(node.id), ctx=type(node.ctx).__name__)
        elif isinstance(node, _ast.Global):
            result["names"] = [self.variable(name) for name in node.names]
            self.declared_globals.update(result["names"])
        elif isinstance(node, _ast.alias):
            result.update(name=node.name, asname=node.asname)
            if node.name != "*":
                result["id"] = node.asname or node.name.split(".")[0]
                result["variable"] = self.variable(result["id"])
        elif isinstance(node, _ast.Attribute):
            self.fields(node, ("value", "ctx"), result)
            result["attr"] = node.attr
        elif isinstance(node, _ast.FunctionDef):
            result = self.function(node)
        elif isinstance(node, _ast.Lambda):
            defaults = self.value(node.args.defaults)
            result = self.in_scope(
                node,
                self.next_table(node, "lambda"),
                None,
                lambda scope: scope.update(args=self.arguments(node.args, defaults), body=self.value(node.body)),
            )
        elif isinstance(node, _ast.ClassDef):
            result = self.class_definition(node)
        elif type(node) in COMPREHENSIONS:
            result = self.comprehension(node)
        else:
            self.fields(node, FIELDS_IN_SYMBOL_TABLE_ORDER.get(type(node), node._fields), result)
        for position in ("lineno", "col_offset"):
            if hasattr(node, position):
                result[position] = getattr(node, position)
        return result

    def function(self, node):
        variable = self.variable(node.name)
        defaults = self.value(node.args.defaults)
        decorators = self.value(node.decorator_list)
        result = self.in_scope(
            node,
            self.next_table(node, node.name),
            None,
            lambda scope: scope.update(args=self.arguments(node.args, defaults), body=self.value(node.body)),
        )
        result.update(id=node.name, variable=variable, decorator_list=decorators)
        return result

    def arguments(self, arguments, defaults):
        result = {"node": "arguments", "defaults": defaults, "args": self.value(arguments.args)}
        for name in ("vararg", "kwarg"):
            spelling = getattr(arguments, name)
            result[name] = spelling and {"node": name, "id": spelling, "variable": self.variable(spelling)}
        return result

    def class_definition(self, node):
        variable = self.variable(node.name)
        outside = {}
        self.fields(node, FIELDS_IN_SYMBOL_TABLE_ORDER[_ast.ClassDef], outside)
        result = self.in_scope(
            node,
            self.next_table(node, node.name),
            node.name,
            lambda scope: self.fields(node, ("body",), scope),
        )
        result.update(outside, id=node.name, variable=variable)
        return result

    def comprehension(self, node):
        first = node.generators[0]
        first_iterable = self.value(first.iter)
        name, results = COMPREHENSIONS[type(node)]

        def write_fields(scope):
            generators = [
                {
                    "node": "comprehension",
                    "target": self.value(first.target),
                    "iter": first_iterable,
                    "ifs": self.value(first.ifs),
                }
            ]
            scope["generators"] = generators + self.value(node.generators[1:])
            self.fields(node, results, scope)

        return self.in_scope(node, self.next_table(node, name), None, write_fields)


def declared_encoding(source):
    tree = parser.suite(source).totuple()
    return tree[2] if tree[0] == symbol.encoding_decl else None


def text_of(source, encoding):
    if source.startswith(codecs.BOM_UTF8):
        source = source[len(codecs.BOM_UTF8) :]
    try:
        text = source.decode(encoding or "ascii")
    except UnicodeDecodeError:
        if encoding is None:
            raise CannotReport("file-not-parseable", "The file has non-ASCII characters but declares no encoding.")
        raise CannotReport("unsupported-encoding", "The file is not valid %s." % encoding)
    return source, text


def tokens_of(source_without_bom):
    result = []
    for kind, string, start, end, _ in tokenize.generate_tokens(io.BytesIO(source_without_bom).readline):
        result.append([token.tok_name[kind], start[0], start[1], end[0], end[1]])
    return result


def report(source):
    try:
        encoding = declared_encoding(source)
        if encoding is not None and codecs.lookup(encoding).name not in ("utf-8", "iso8859-1", "ascii"):
            raise CannotReport("unsupported-encoding", "The encoding %s is not supported." % encoding)
        source_without_bom, _ = text_of(source, encoding)
        if re.search(r"\r(?!\n)", source):
            raise CannotReport("unsupported-line-break", "The file has a carriage return without a line feed.")
        compile(source, FILE_NAME, "exec", 0, DO_NOT_INHERIT_FLAGS)
        tree = compile(source, FILE_NAME, "exec", _ast.PyCF_ONLY_AST, DO_NOT_INHERIT_FLAGS)
        table = _symtable.symtable(source, FILE_NAME, "exec")
        return {
            "encoding": encoding or "ascii",
            "tree": TreeWriter().module(tree, table),
            "tokens": tokens_of(source_without_bom),
        }
    except CannotReport as error:
        return {"error": {"code": error.code, "message": error.message, "line": error.line}}
    except (SyntaxError, parser.ParserError, tokenize.TokenError, LookupError, TypeError, ValueError) as error:
        message = "CPython 2.7 cannot compile the file: %s" % (getattr(error, "msg", None) or error)
        return {"error": {"code": "file-not-parseable", "message": message, "line": getattr(error, "lineno", 1) or 1}}
    except (RuntimeError, MemoryError):
        return {"error": {"code": "syntax-not-supported", "message": "The code is nested too deeply.", "line": 1}}


def main():
    request = json.load(sys.stdin)
    reports = [report(base64.b64decode(source)) for source in request["sources"]]
    version = {"implementation": platform.python_implementation(), "version": list(sys.version_info[:3])}
    json.dump({"python": version, "reports": reports}, sys.stdout)


if __name__ == "__main__":
    main()
