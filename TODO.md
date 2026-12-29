# To do

- Support selections at module level; refuse them when a file of the workspace calls `execfile` or `exec` with separate locals.
- Support `additionalOccurrences` in Extract Variable.
- Support what RiktigRefactor.Python supports in Extract Non-capturing Lambda / IIFE and Extract Method:
  - statements that define a function or class;
  - statements that delete a variable that only they use;
  - an expression in a class body (IIFE only);
  - a variable assigned in a `with` whose context managers are calls of the builtin `open`, which never swallows an exception, counts as assigned;
  - assignments in a `try` that are followed only by statements that copy constants and local variables;
  - a variable of an outer function that changes, when the selection reads it before it runs any code;
  - a generator expression in a loop that a builtin such as `sum` uses up at once.
- Stop refusing Extract Method and Extract Variable for `sys.exc_info` alone, also when its traceback is passed on, because most code only logs the exception or raises it again.
  Code of the workspace that reads frames from a traceback, such as `tb_frame`, still refuses.
  Document the limitation: a library that prints the local variables of a traceback can show other variables than before.
- The [`experimental` option](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#experimental-refactorings), checked in the library, for every refactoring: only the MCP server asks for it so far.
- The [`request` command](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/library-cli-mcp-and-editor-interfaces.md#cli), which takes a JSON request.
- On the command line, as the MCP server does, report a position outside its file, and with `--json` also a file outside the workspace, as a [mistake in the request](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/library-cli-mcp-and-editor-interfaces.md#mistakes-in-a-request), and check that a workspace that is only a part of a project is one too.
- Refuse a conflict that the specification predicts with a code of its own, not `internal-verification-failed`.
- Succeed with the warning `comment-lost`, instead of refusing, when a comment or documentation would be lost.
- Follow the rules on [caller information](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#caller-information), [moving and copying statements](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#moving-and-copying-statements), [members with a role](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#members-with-a-role) and [new names](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#new-names).
- [`llms.txt`](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/ai-agent-support.md#llmstxt), and a `SKILL.md` with the table of [when-and-why.md](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/refactorings/when-and-why.md#by-goal).
- `--commit`, `verify-commit`, `report-issue` (then name it in the MCP server's text for a crash), and opt-in telemetry.
- Ship riktig-py2 [standalone](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#standalone): an executable with an embedded interpreter, which asks the project's own Python for what depends on its version.
- Check that a Dependabot pull request merges by itself.
- Fix the findings of `mypy --strict` on the own Python 3 code (133):
  - 98 use a value that may be `None`, without a check that mypy can follow;
  - 14 have an annotation without type arguments, where Change Type Annotation of riktig-py refuses to give them (`annotations-may-be-read` 11, `old-type-not-certain` 3): 9 in tests with `@pytest.mark.parametrize`, 3 in `tests/test_refusal_codes.py`, `SourceFile.__init__`, and `check_program`;
  - 21 others: 6 return `Any`, 4 pass arguments on as `object`, 4 use a selection without narrowing its class, 3 use an `object` as a collection, 2 cannot infer a lambda, 1 calls one, and 1 reconfigures `sys.stdout`.
