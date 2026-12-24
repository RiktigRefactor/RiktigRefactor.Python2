"""Extract Non-capturing Lambda / IIFE: docs/extract-iife.md says what it does and why that preserves behavior."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from riktigrefactor_py2.assignment import (
    AssignmentStates,
    list_comprehension_that_assigned,
    names_assigned_before,
    names_read_after,
)
from riktigrefactor_py2.dynamic_access import SEES_ITS_CALLER
from riktigrefactor_py2.exception_state import refuse_visible_exception_state
from riktigrefactor_py2.function_body_syntax import (
    refuse_changed_truth_tests,
    refuse_part_of_constant,
    refuse_unsupported_syntax,
)
from riktigrefactor_py2.interpreter import Python27
from riktigrefactor_py2.protocol import Position, RefusalError, TextEdit
from riktigrefactor_py2.selection import SelectedExpression, SelectedStatements, selection_at
from riktigrefactor_py2.source_file import SourceFile
from riktigrefactor_py2.syntax_tree import STATEMENT_KINDS, Node, scope_of
from riktigrefactor_py2.unsafe_code import (
    ProgramAccess,
    refuse_builtins_as_values,
    refuse_builtins_that_read_scopes,
    refuse_frame_inspection_reached_from,
    refuse_mixed_indentation,
    refuse_names_added_at_run_time,
)
from riktigrefactor_py2.variables import Use, Variables, is_in_loop, runs_later
from riktigrefactor_py2.verification import verify_expression, verify_statements
from riktigrefactor_py2.workspace import Workspace

READS_GLOBALS = {"globals": "dynamic-access-possible"}
MOST_ARGUMENTS_IN_PYTHON_27 = 255


@dataclass(frozen=True)
class Flow:
    """The variables that go into and come out of the new function, as the source spells them."""

    parameters: list[str]
    results: list[str]
    call_statement: Literal["Assign", "Expr", "Return"]
    """What the call of the function becomes, when the selection is statements."""

    def statement_with(self, call: str) -> str:
        if self.call_statement == "Assign":
            return f"{', '.join(self.results)} = {call}"
        return f"return {call}" if self.call_statement == "Return" else call


def extract_iife(file: SourceFile, start: Position, end: Position, workspace: Workspace, python27: Python27) -> list[TextEdit]:
    selection = selection_at(file, start, end, python27)
    variables = Variables(file.tree)
    program = ProgramAccess(file, workspace, python27)
    refuse_mixed_indentation(file)
    refuse_builtins_as_values(program)
    if isinstance(selection, SelectedExpression):
        return _extract_expression(selection, variables, program)
    return _extract_statements(selection, variables, program)


def _extract_expression(selection: SelectedExpression, variables: Variables, program: ProgramAccess) -> list[TextEdit]:
    file, expression = selection.file, selection.expression
    flow = flow_of_expression(selection, variables, program)
    names = ", ".join(flow.parameters)
    body = file.text[selection.start : selection.end]
    if expression.kind in {"Tuple", "GeneratorExp"} and not is_in_parentheses(selection):
        body = f"({body})"
    header = f"lambda {names}:" if names else "lambda:"
    new_text = f"({header} {body})({names})"
    result = file.with_replacement(selection.start, selection.end, new_text)
    verify_expression(file, expression, result, flow.parameters, program.python27)
    return [file.edit(selection.start, selection.end, new_text)]


def _extract_statements(selection: SelectedStatements, variables: Variables, program: ProgramAccess) -> list[TextEdit]:
    file = selection.file
    flow = flow_of_statements(selection, variables, program)
    name = _unused_function_name(file)
    first_line, last_line = file.line_of(selection.start), file.line_of(selection.end)
    indentation = file.text[file.line_starts[first_line - 1] : selection.start]
    unit = _indentation_unit(selection.statements[0], file, indentation)
    line_break = "\r\n" if file.line_text(first_line).endswith("\r\n") else "\n"

    call = f"{name}({', '.join(flow.parameters)})"
    lines = [f"{indentation}def {call}:", _indented_lines(file, first_line, last_line, unit)]
    if flow.results:
        lines.append(f"{indentation}{unit}return {', '.join(flow.results)}")
    lines.append(indentation + flow.statement_with(call))
    new_text = line_break.join(lines)

    start = file.line_starts[first_line - 1]
    end = end_of_line(file, last_line)
    result = file.with_replacement(start, end, new_text)
    verify_statements(
        file, selection.statements, result, name, flow.parameters, flow.results, flow.call_statement, program.python27
    )
    return [file.edit(start, end, new_text)]


def flow_of_expression(selection: SelectedExpression, variables: Variables, program: ProgramAccess) -> Flow:
    """Refuses unless the expression can run in a function that gets the variables it reads as arguments."""
    file, expression = selection.file, selection.expression
    function = function_around(file, expression)
    if expression.parent.kind == "Expr":
        _refuse_docstring(file, expression.parent, function)
    refuse_unsupported_syntax(file, [expression])
    refuse_names_added_at_run_time(file, expression)
    refuse_builtins_that_read_scopes(file, [expression], SEES_ITS_CALLER | READS_GLOBALS, "selection")
    refuse_frame_inspection_reached_from(program, [expression])
    assigned = names_assigned_before(expression, function)
    bound_here = _variables_of_list_comprehensions(file, expression, function, variables)
    kept_inside = _variables_of_inner_functions(file, bound_here, function, [expression], variables)
    parameters: dict[str, str] = {}
    for use in _uses_of_outer_variables(variables, [expression]):
        comprehension = list_comprehension_that_assigned(use.variable, use.node, function)
        is_assigned_inside = not use.reads or (comprehension is not None and comprehension.is_inside([expression]))
        if use.owner is function and (use.variable in kept_inside or is_assigned_inside):
            continue
        _refuse_if_value_can_change(file, use, function, variables)
        if use.owner is function and use.variable not in assigned:
            raise _possibly_unbound(file, use)
        parameters.setdefault(use.variable, use.node["id"])
    refuse_part_of_constant(file, expression)
    refuse_changed_truth_tests(file, expression)
    return _checked_flow(file, expression, Flow(list(parameters.values()), [], "Expr"))


def flow_of_statements(selection: SelectedStatements, variables: Variables, program: ProgramAccess) -> Flow:
    """Refuses unless the statements can run in a function that gets the variables it reads and returns those it assigns."""
    file, statements = selection.file, selection.statements
    function = function_around(file, statements[0])
    if function.kind != "FunctionDef":
        raise RefusalError("invalid-selection", "Statements must be in a function.", file.start_of(statements[0]))
    _refuse_docstring(file, statements[0], function)
    ends_the_function = statements[-1] is function["body"][-1]
    refuse_unsupported_syntax(file, statements, also_allowed=frozenset({"Return"} if ends_the_function else ()))
    returns = any(node.kind == "Return" for statement in statements for node in statement.walk())
    refuse_names_added_at_run_time(file, statements[0])
    refuse_builtins_that_read_scopes(file, statements, SEES_ITS_CALLER | READS_GLOBALS, "selection")
    refuse_builtins_that_read_scopes(file, [function], SEES_ITS_CALLER, "function")
    refuse_frame_inspection_reached_from(program, statements)
    if not _function_ends_after(statements[-1], function):
        refuse_visible_exception_state(program, statements, function)

    uses = _uses_of_outer_variables(variables, statements)
    bound_here = _variables_bound(file, statements, function, variables)
    kept_inside = _variables_of_inner_functions(file, bound_here, function, statements, variables)
    exchanged = bound_here - kept_inside
    all_uses_outside = [
        use for variable in exchanged for use in variables.uses_of(function, variable) if not use.node.is_inside(statements)
    ]
    read_later = names_read_after(statements, exchanged, [use.node for use in all_uses_outside if use.reads], function)
    _refuse_lost_writes(file, statements, function, read_later)

    assigned_before = names_assigned_before(statements[0], function)
    states = AssignmentStates({})
    assigned_after = states.after_block(statements, frozenset())
    nothing_runs_after = assigned_after is None or returns
    parameters: dict[str, str] = {}
    results: dict[str, str] = {}
    for use in uses:
        spelling = use.node["id"]
        if use.variable in kept_inside and use.owner is function:
            continue
        if use.owner is function and use.variable in bound_here:
            reads_old_value = use.reads and use.variable not in states.at(use.node, function)
            may_keep_old_value = not nothing_runs_after and use.variable not in assigned_after
            is_kept = use.variable in read_later or use.variable in assigned_before
            if reads_old_value or (may_keep_old_value and is_kept):
                if use.variable not in assigned_before:
                    raise _possibly_unbound(file, use)
                parameters.setdefault(use.variable, spelling)
            if use.binds:
                results.setdefault(use.variable, spelling)
        else:
            _refuse_if_value_can_change(file, use, function, variables)
            if use.owner is function and use.variable not in assigned_before:
                raise _possibly_unbound(file, use)
            parameters.setdefault(use.variable, spelling)
    if nothing_runs_after:
        results = {}
    else:
        results = {name: spelling for name, spelling in results.items() if name in assigned_after | parameters.keys()}
    _refuse_moved_declaration(file, bound_here - results.keys(), function, statements, variables)
    call_statement: Literal["Assign", "Expr", "Return"] = "Assign" if results else "Expr"
    if returns and not _is_generator(function):
        call_statement = "Return"
    return _checked_flow(file, statements[0], Flow(list(parameters.values()), list(results.values()), call_statement))


def _variables_of_list_comprehensions(file: SourceFile, expression: Node, function: Node, variables: Variables) -> set[str]:
    """In Python 2 the variables of a list comprehension are variables of the function; in the lambda they would stay inside."""
    bound = {use.variable for use in variables.uses_inside([expression]) if use.binds and use.owner is function}
    statement = next((node for node in expression.ancestors() if node.kind in STATEMENT_KINDS or node is function), function)

    def is_assigned_again(use: Use) -> bool:
        comprehension = list_comprehension_that_assigned(use.variable, use.node, function)
        return comprehension is not None and not expression.is_inside([comprehension])

    for variable in sorted(bound):
        reads = [
            use.node
            for use in variables.uses_of(function, variable)
            if use.reads and not use.node.is_inside([expression]) and not is_assigned_again(use)
        ]
        is_read_later = any(read.is_inside([statement]) for read in reads) or (
            statement is not function and names_read_after([statement], {variable}, reads, function)
        )
        if is_read_later:
            raise RefusalError(
                "list-comprehension-variable-escapes",
                f"The list comprehension assigns `{variable}` in the function, and other code may read it.",
                file.start_of(reads[0]),
                "Select whole statements.",
            )
    return bound


def _refuse_docstring(file: SourceFile, statement: Node, function: Node) -> None:
    if function.kind == "FunctionDef" and statement is function["body"][0] and is_string_statement(statement):
        raise RefusalError("docstring-in-selection", "The selection has the docstring of the function.", file.start_of(statement))


def is_string_statement(statement: Node) -> bool:
    return statement.kind == "Expr" and statement["value"].kind == "Str"


def _is_generator(function: Node) -> bool:
    """`return` with a value is a syntax error in a generator of Python 2."""
    return any(node.kind == "Yield" and scope_of(node) is function for node in function.walk())


def _refuse_moved_declaration(
    file: SourceFile, not_assigned: set[str], function: Node, statements: list[Node], variables: Variables
) -> None:
    """A variable is local because the function binds it; without that, the other uses would mean a global."""
    for variable in sorted(not_assigned):
        outside = [use for use in variables.uses_of(function, variable) if not use.node.is_inside(statements)]
        if outside and not any(use.binds for use in outside):
            raise RefusalError(
                "declaration-escapes",
                f"Only the selection assigns `{variable}`; without that, its other uses would mean a global variable.",
                file.start_of(outside[0].node),
            )


def function_around(file: SourceFile, node: Node) -> Node:
    scope = scope_of(node)
    if scope.kind == "Module":
        raise RefusalError(
            "selection-at-module-level", "The selection is not in a function; its variables are global.", file.start_of(node)
        )
    if scope.kind == "ClassDef":
        raise RefusalError(
            "selection-in-class-body", "The selection is in a class body, whose names a function cannot see.", file.start_of(node)
        )
    return scope


def _uses_of_outer_variables(variables: Variables, selected: list[Node]) -> list[Use]:
    """Leaves out globals, builtins, and the variables of functions inside the selection."""
    return [use for use in variables.uses_inside(selected) if use.owner is not None and not use.owner.is_inside(selected)]


def _variables_bound(file: SourceFile, statements: list[Node], function: Node, variables: Variables) -> set[str]:
    bound = set()
    for use in variables.uses_inside(statements):
        if use.binds and use.scope is function:
            if use.owner is None:
                raise RefusalError(
                    "global-write",
                    f"The selection assigns `{use.node['id']}`, which the function declares `global`.",
                    file.start_of(use.node),
                )
            bound.add(use.variable)
    return bound


def _variables_of_inner_functions(
    file: SourceFile, bound_here: set[str], function: Node, statements: list[Node], variables: Variables
) -> set[str]:
    """The assigned variables that inner functions share; they can move only when every use of them moves."""
    kept_inside = set()
    for variable in bound_here:
        uses = variables.uses_of(function, variable)
        captures = [use for use in uses if use.runs_later]
        if not captures:
            continue
        if is_in_loop(statements[0], function) or not all(use.node.is_inside(statements) for use in uses):
            raise _closure(file, captures[0])
        kept_inside.add(variable)
    return kept_inside


def _refuse_if_value_can_change(file: SourceFile, use: Use, function: Node, variables: Variables) -> None:
    """The new function gets a copy, which is only the same for an inner function if the variable never changes again."""
    if use.owner is function and not use.runs_later:
        return
    if use.owner is not function and not runs_later(function, use.owner):
        if use.variable not in names_assigned_before(function, use.owner):
            raise _possibly_unbound(file, use)
        return
    reader = use.scope if use.owner is function else function
    if not variables.never_changes_after(use.owner, use.variable, reader):
        raise _closure(file, use)


def _closure(file: SourceFile, use: Use) -> RefusalError:
    return RefusalError(
        "closure-captures-variable",
        f"An inner function uses `{use.node['id']}` of a function around it, which may be assigned at another time.",
        file.start_of(use.node),
    )


def _possibly_unbound(file: SourceFile, use: Use) -> RefusalError:
    return RefusalError(
        "possibly-unbound-variable", f"`{use.node['id']}` might not be assigned before the selection.", file.start_of(use.node)
    )


def _checked_flow(file: SourceFile, node: Node, flow: Flow) -> Flow:
    if len(flow.parameters) > MOST_ARGUMENTS_IN_PYTHON_27:
        raise RefusalError("too-many-parameters", "Python 2.7 allows only 255 arguments.", file.start_of(node))
    return flow


def _function_ends_after(statement: Node, function: Node) -> bool:
    node = statement
    while node is not function:
        parent = node.parent
        if parent.kind not in {"If", "FunctionDef"}:
            return False
        if node is not parent["body"][-1] and not (parent.kind == "If" and parent["orelse"] and node is parent["orelse"][-1]):
            return False
        node = parent
    return True


def _refuse_lost_writes(file: SourceFile, statements: list[Node], function: Node, read_later: set[str]) -> None:
    if not read_later or not _code_runs_after_an_exception(statements, function):
        return
    *earlier, last = statements
    early_writes = {
        node["variable"]
        for statement in ([*earlier] if _assigns_in_its_last_step(last) else statements)
        for node in statement.walk()
        if "variable" in node.fields and not (node.kind == "Name" and node["ctx"] == "Load")
    }
    if early_writes & read_later:
        raise RefusalError(
            "writes-lost-on-exception",
            f"If the selection raises, `{min(early_writes & read_later)}` would keep its old value, and code that runs "
            "after the exception is caught may read it.",
            file.start_of(statements[0]),
        )


def _code_runs_after_an_exception(statements: list[Node], function: Node) -> bool:
    """Whether code of the function that can read a variable may run after the selection raised."""
    child = statements[0]
    for node in child.ancestors():
        if node is function:
            return False
        if node.kind == "With":
            return True  # The context manager may swallow the exception.
        if node.kind in {"TryExcept", "TryFinally"} and any(child is statement for statement in node["body"]):
            is_harmless = node.kind == "TryExcept" and all(_leaves_at_once(handler, statements) for handler in node["handlers"])
            if not is_harmless:
                return True
        child = node
    return False


def _leaves_at_once(handler: Node, statements: list[Node]) -> bool:
    """Whether the `except` clause only returns or raises, without a variable that the selection changes."""
    changed = {
        node["variable"]
        for statement in statements
        for node in statement.walk()
        if "variable" in node.fields and not (node.kind == "Name" and node["ctx"] == "Load")
    }
    [first, *others] = handler["body"]
    return (
        not others
        and first.kind in {"Return", "Raise"}
        and not any(node.fields.get("variable") in changed for node in handler.walk())
    )


def _assigns_in_its_last_step(statement: Node) -> bool:
    if statement.kind == "AugAssign":
        return statement["target"].kind == "Name"
    if statement.kind != "Assign":
        return False
    targets = statement["targets"]
    if len(targets) == 1 and targets[0].kind in {"Tuple", "List"}:
        targets = targets[0]["elts"]
    return all(target.kind == "Name" for target in targets)


def end_of_line(file: SourceFile, line: int) -> int:
    """Leaves out the line break."""
    return file.line_starts[line - 1] + len(file.line_text(line).rstrip("\r\n"))


def is_in_parentheses(selection: SelectedExpression) -> bool:
    depth = 0
    text = selection.file.text
    for token in selection.file.tokens:
        if token.kind != "OP" or token.start < selection.start or token.end > selection.end:
            continue
        operator = text[token.start : token.end]
        depth += (operator in "([{") - (operator in ")]}")
        if depth == 0:
            return operator == ")" and text[selection.start] == "(" and token.end == selection.end
    return False


def _unused_function_name(file: SourceFile) -> str:
    number = 1
    while f"_extracted{number}" in file.text:
        number += 1
    return f"_extracted{number}"


def _indentation_unit(statement: Node, file: SourceFile, indentation: str) -> str:
    outer_line = file.line_text(statement.parent.line)
    outer_indentation = outer_line[: len(outer_line) - len(outer_line.lstrip())]
    if indentation.startswith(outer_indentation) and len(indentation) > len(outer_indentation):
        return indentation[len(outer_indentation) :]
    return "    "


def _indented_lines(file: SourceFile, first_line: int, last_line: int, unit: str) -> str:
    """Without the last line break. Lines that start inside a string stay as they are."""
    strings = [token for token in file.tokens if token.kind == "STRING"]
    text = ""
    for number in range(first_line, last_line + 1):
        start = file.line_starts[number - 1]
        line = file.line_text(number)
        is_in_string = any(string.start < start < string.end for string in strings)
        text += line if is_in_string or not line.strip() else unit + line
    return text.rstrip("\r\n")
