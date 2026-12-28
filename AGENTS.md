# AGENTS.md

Refactorings for Python 2.7 code on CPython.
The specification is the source of truth: <https://github.com/RiktigRefactor/riktigrefactor.spec>
A refactoring gets its ✅ only by the steps in [hardening.md](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/hardening.md).

## Layout

- The Python 3 code is in `tool/`, so that riktig-py, which cannot parse the Python 2 files in `tests/cases/` and `fuzz/futurize/`, can use it as its workspace.
- Run riktig-py with `--workspace tool`.

## Architecture

- The tool runs on Python 3 and edits the source.
- CPython 2.7 parses the code under refactoring, and reports its syntax tree, scopes and positions as JSON.
- CPython 2.7 also verifies the result.
- Never parse the code under refactoring with Python 3.

### Modules

All in `tool/src/riktigrefactor_py2/`:

- `python27/report.py`: the only code that runs on 2.7; it reports the syntax tree, scopes and tokens.
- `interpreter.py`: finds and runs CPython 2.7.
- `source_file.py`, `syntax_tree.py`: the reported file and tree; offsets count characters.
- `selection.py`: finds the selected expression or statements by having 2.7 parse the file with a placeholder in their place, because 2.7 reports no end positions.
- `workspace.py`: the files of the workspace, and the trees of the Python ones.
- `variables.py`: every use of a variable and the scope that owns it.
- `assignment.py`: which variables are certainly assigned at a place, and which are read later.
- `dynamic_access.py`: what a file can reach by its spelling at run time.
- `reached_code.py`: follows calls by name through the workspace.
- `unsafe_code.py`, `function_body_syntax.py`: what is refused before any analysis.
- `verification.py`: compares the tree and scopes of the result with the original.
- `extract_iife.py`: `flow_of_expression` and `flow_of_statements` give the parameters and results of a new function.
- `exception_information.py`: which uses of `sys.exc_info` could give other code the traceback.
- `exception_state.py`: whether later code could see an exception that the selection handled.
- `extract_method.py`: uses that flow, and finds the place for the function in the module.
- `extract_variable.py`: uses `evaluation_order.py` (what the statement evaluates before the selection) and `stability.py` (which of that can run later).
- `new_name.py`: refuses a name that the file already uses, or that has a role.
- `name_in_workspace.py`: refuses a name that the rest of the workspace may look up in the module.
- `unsafe_at_module_level.py`: what is refused because the function is found through a global variable.
- `markers.py`, `selection_pattern.py`: how a request gives the selection.
- `refactoring.py`: runs the refactoring that a request asks for.
- `commit_message.py`: the suggested commit message; a new refactoring needs a title and a subject there.
- `explanations.py`: what each refusal code means; `RIKTIG_WRITE_EXPECTED=1 ./build-and-test` copies the meanings to `docs/refusal-codes.md`.
- `cli.py`: the command line, a thin wrapper of `refactoring.py`.
- `mcp_server.py`, `mcp_tools.py`: the [MCP server](docs/mcp.md), another thin wrapper of it.
- `tool_descriptions.py`: what the MCP server says to agents; a new refactoring needs an entry there.

## Test cases

- Cases are in `tests/cases/`; those of Extract IIFE also run through Extract Method.
- They have the [specification's format](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/test-case-format.md).
- `RIKTIG_WRITE_EXPECTED=1 ./build-and-test` writes `expected/`; read it before you keep it.
- Cite the [Python 2.7 Language Reference](https://docs.python.org/2.7/reference/) as `Python 2.7 §7.4 The try statement`.
- After a change to the analysis, also run `tool/fuzz/behavior.py`.

## Working rules

- When asked to build or test, run `./build-and-test`, and run it before each commit.
- Think before coding. State assumptions, surface tradeoffs, push back when warranted.
- Simplicity first. Minimum code that solves the problem. Nothing speculative.
- Surgical changes. Touch only what you must. Clean up only your own mess.
- Goal-driven execution. Define success criteria. Loop until verified.
