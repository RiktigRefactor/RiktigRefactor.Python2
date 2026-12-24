# Refusal codes

Codes are stable; messages may change.

| Code | Meaning |
|---|---|
| `break-in-selection` | The selection contains a `break` of a loop around it. |
| `closure-captures-variable` | An inner function or generator expression shares a variable that may be assigned at another time. |
| `constant-expression` | The selection is part of a constant, which CPython 2.7 computes once and shares. |
| `continue-in-selection` | The selection contains a `continue` of a loop around it. |
| `declaration-escapes` | Only the selection assigns a variable that the rest of the function uses, and the call would not assign it, so the rest would read a global variable. |
| `deletes-variable` | The selection deletes a variable. |
| `docstring-in-selection` | The selection has a docstring, or for Extract Method starts with a string that would become one. |
| `dynamic-access-possible` | Code of the workspace could find or list the names of the module, for example with `eval`, `globals()`, or `sys.modules`; or the selection uses `globals`. |
| `eval-in-function` | The selection, or the function around selected statements, uses `eval` or `input`, or a Python file of the workspace uses one as a value. |
| `evaluated-conditionally` | The selection might not be evaluated exactly once each time its statement runs. |
| `evaluation-order-changes` | The statement evaluates something before the selection, and swapping them may show. |
| `exception-state-visible` | The rest of the function, or a function that it names, reads the current exception, and could see one that the selection handled. |
| `exec-in-function` | The function uses `exec`, the selection or the function around selected statements uses `execfile`, or a Python file of the workspace uses `execfile` as a value. |
| `expression-is-assignment-target` | The selected expression is assigned to or deleted. |
| `file-not-found` | The file is not in the workspace. |
| `file-not-parseable` | CPython 2.7 cannot compile the file. |
| `frame-inspection` | The selection can call code that reads `f_locals`; for Extract Variable, the function or code that it names uses stack frames, tracebacks, or closures; for Extract Method, a Python file of the workspace does. |
| `function-name-has-a-role` | Python or a test framework looks up functions with such a name. |
| `function-name-taken` | The name is a builtin, or the file or a submodule has it, or another file of the workspace may use it to look something up in the module. |
| `global-write` | The selection has a `global` declaration, or assigns a variable declared `global`. |
| `internal-verification-failed` | The result failed a check; this is a bug in the tool. |
| `invalid-function-name` | The new name is not an identifier, or is a keyword. |
| `invalid-selection-pattern` | The pattern is not a regular expression, or has the wrong number of groups. |
| `invalid-selection` | The selection is not one expression or whole statements of one block that fill their lines. |
| `invalid-variable-name` | The new name is not an identifier, is a keyword or `None`, or starts with two underscores. |
| `list-comprehension-variable-escapes` | The selected expression has a list comprehension, whose variable is one of the function in Python 2, and other code may read it. |
| `locals-in-function` | The selection, or the function around selected statements, uses `locals`, or a Python file of the workspace uses it as a value. |
| `may-run-at-interpreter-exit` | The selection may run when the interpreter exits, after CPython 2.7 set the global variables to `None`: it is in a `__del__` method, a callback of a weak reference, or a clause of a suspended generator, or in a function that one of these names. |
| `mixed-indentation` | The file is indented with both tabs and spaces. |
| `no-place-for-function` | The statement around the selection does not start its own line, so the function cannot go before it. |
| `pattern-ambiguous` | The pattern matches more than once. |
| `pattern-not-found` | The pattern matches nowhere. |
| `possibly-unbound-variable` | A variable that the new function needs might not be assigned yet. |
| `private-name-in-class` | The selection has a `__x` name, which has another name outside the class. |
| `python27-not-usable` | CPython 2.7.18 was not found or did not run. |
| `return-in-selection` | The selection contains `return`, and is not the end of the function's body. |
| `selection-at-module-level` | The selection is not in a function. |
| `selection-in-class-body` | The selection is directly in a class body. |
| `selection-pattern-mismatch` | The pattern does not describe the selected text. |
| `star-import` | The function has `import *`; or for Extract Method, a star import may bind the new name in the file, or copy it to another file. |
| `statement-not-supported` | No assignment can go before the statement around the selection, or the selection is in a part of it that is not supported. |
| `syntax-not-supported` | The selection has syntax that is not on the allow-list, or the code is nested too deeply. |
| `too-many-parameters` | The new function would need more than 255 arguments. |
| `truth-test-count-changes` | An operand of a condition would be tested for truth twice. |
| `unsupported-encoding` | The file is not UTF-8, Latin-1, or ASCII. |
| `unsupported-line-break` | The file has a carriage return without a line feed. |
| `unsupported-scoping` | The scopes that CPython reports do not match the syntax tree. |
| `variable-name-taken` | The function, or code in it, already uses the name. |
| `vars-in-function` | The selection, or the function around selected statements, uses `vars` or `dir`, or a Python file of the workspace uses one as a value. |
| `writes-lost-on-exception` | An exception could lose an assignment that later code reads. |
| `yield-in-selection` | The selection contains `yield`. |
