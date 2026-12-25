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
- The [`experimental` option](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#experimental-refactorings), checked in the library, for every refactoring.
- The [`request` command](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/library-cli-mcp-and-editor-interfaces.md#cli), which takes a JSON request.
- Report a file outside the workspace, or a position outside its file, as a [mistake in the request](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/library-cli-mcp-and-editor-interfaces.md#mistakes-in-a-request), and check that a workspace that is only a part of a project is one too.
- Before [writing a file](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/library-cli-mcp-and-editor-interfaces.md#writing-files), check that it can be written and has not changed since the tool read it.
- Refuse a conflict that the specification predicts with a code of its own, not `internal-verification-failed`.
- Succeed with the warning `comment-lost`, instead of refusing, when a comment or documentation would be lost.
- Follow the rules on [caller information](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#caller-information), [moving and copying statements](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#moving-and-copying-statements), [members with a role](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#members-with-a-role) and [new names](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#new-names).
- [`llms.txt`](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/ai-agent-support.md#llmstxt), and a `SKILL.md` with the table of [when-and-why.md](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/refactorings/when-and-why.md#by-goal).
- Batch mode, `--commit`, `verify-commit`, `report-issue`, and opt-in telemetry.
- Ship riktig-py2 [standalone](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/correctness-and-refusal-principles.md#standalone): an executable with an embedded interpreter, which asks the project's own Python for what depends on its version.
- Check that a Dependabot pull request merges by itself.
