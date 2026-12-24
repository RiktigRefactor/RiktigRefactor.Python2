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
- Stop refusing Extract Method and Extract Variable when the function around the selection, or code that it names, only uses `sys.exc_info`; keep refusing code that reads frames from a traceback, such as `tb_frame`.
