# Refusal codes

Codes are stable; messages may change.

| Code | Meaning |
|---|---|
| `break-in-selection` | The selection contains a `break` of a loop around it, and a new function cannot leave a loop of its caller. |
| `closure-captures-variable` | An inner function or generator expression shares a variable that may be assigned at another time. The new function would have a copy, so one of them could see an old value. |
| `constant-expression` | The selection is part of a constant, which CPython 2.7 computes once and shares. Apart from it, the constant would be a new object each time. |
| `continue-in-selection` | The selection contains a `continue` of a loop around it, and a new function cannot continue a loop of its caller. |
| `declaration-escapes` | Only the selection assigns a variable that the rest of the function uses, and the call would not assign it, so the rest would read a global variable. |
| `deletes-variable` | The selection deletes a variable. In a new function that would leave the variable of the caller assigned. |
| `docstring-in-selection` | The selection has a docstring, or for Extract Method starts with a string that would become one. A program can read docstrings. |
| `dynamic-access-possible` | The function around the selection, or code that it names, could find or list the names of the module, for example with `eval`, `globals()`, or `sys.modules`; or the selection uses `globals`. Such code could see the new function. |
| `eval-in-function` | The selection, or the function around selected statements, uses `eval` or `input`, or a Python file of the workspace uses one as a value. The code that these run can read any variable by its name, and a new function has other ones. |
| `evaluated-conditionally` | The selection might not be evaluated exactly once each time its statement runs, as after `and` or in a loop's condition. The new variable would always be evaluated once. |
| `evaluation-order-changes` | The statement evaluates something before the selection, and swapping them may show, because one of them can run code that affects the other. |
| `exception-state-visible` | The rest of the function, or a function that it names, reads the current exception, and could see one that the selection handled. CPython 2.7 forgets a handled exception when the function that handled it returns. |
| `exec-in-function` | The function uses `exec`, the selection or the function around selected statements uses `execfile`, or a Python file of the workspace uses `execfile` as a value. The code that these run can read or assign any variable by its name. |
| `experimental-refactoring` | The refactoring is experimental: it might change behavior in cases that nobody has found yet. In this tool every refactoring is. |
| `expression-is-assignment-target` | The selected expression is assigned to or deleted, so it is a place and has no value to extract. |
| `file-not-found` | The file is not in the workspace. |
| `file-not-parseable` | CPython 2.7 cannot compile the file, so nothing is known about what it does. |
| `frame-inspection` | The selection can call code that reads `f_locals`; for Extract Method and Extract Variable, the function or code that it names uses stack frames, tracebacks, or closures. Such code could see the new function or variable. |
| `function-name-has-a-role` | Python or a test framework looks up functions with such a name, and could call the new one. |
| `function-name-taken` | The name is a builtin, or the file or a submodule has it, or another file of the workspace may use it to look something up in the module. The new function could take the place of what the name means now. |
| `global-write` | The selection has a `global` declaration, or assigns a variable declared `global`. In a new function the assignment would make a local variable instead. |
| `internal-verification-failed` | The result failed a check; this is a bug in the tool. Nothing was changed. |
| `invalid-function-name` | The new name is not an identifier, or is a keyword. |
| `invalid-selection` | The selection is not one expression or whole statements of one block that fill their lines. |
| `invalid-selection-pattern` | The pattern is not a regular expression, or has the wrong number of groups. |
| `invalid-variable-name` | The new name is not an identifier, is a keyword or `None`, or starts with two underscores. |
| `list-comprehension-variable-escapes` | The selected expression has a list comprehension, whose variable is one of the function in Python 2, and other code may read it. In the new function that variable would stay inside. |
| `locals-in-function` | The selection, or the function around selected statements, uses `locals`, or a Python file of the workspace uses it as a value. In a new function `locals` gives other variables. |
| `may-run-at-interpreter-exit` | The selection may run when the interpreter exits, after CPython 2.7 set the global variables to `None`: it is in a `__del__` method, a callback of a weak reference, or a clause of a suspended generator, or in a function that one of these names. The call would then not find the new function. |
| `mixed-indentation` | The file is indented with both tabs and spaces, so indenting the moved lines could change which block they are in. |
| `no-place-for-function` | The statement around the selection does not start its own line, so the function cannot go before it. |
| `pattern-ambiguous` | The pattern matches more than once, and the tool does not guess which place is meant. |
| `pattern-not-found` | The pattern matches nowhere in the file. |
| `possibly-unbound-variable` | A variable that the new function needs might not be assigned yet. Passing it would raise an exception where the code raised none, or raised it later. |
| `private-name-in-class` | The selection has a `__x` name, which has another name outside the class, so a new function there would not find it. |
| `python27-not-usable` | CPython 2.7.18 was not found or did not run, and the tool needs it to read the code. |
| `return-in-selection` | The selection contains `return`, and is not the end of the function's body. In a new function, `return` would leave only that one, and the rest of the function would run. |
| `selection-at-module-level` | The selection is not in a function, so its variables are global, and any code may use them. |
| `selection-in-class-body` | The selection is directly in a class body, whose names a function cannot see. |
| `selection-pattern-mismatch` | The pattern does not describe the selected text, so the location may be wrong, and the tool would change other code. |
| `star-import` | The function has `import *`; or for Extract Method, a star import may bind the new name in the file, or copy it to another file. It is not known which names a star import binds. |
| `statement-not-supported` | No assignment can go before the statement around the selection, or the selection is in a part of it that is not supported. |
| `syntax-not-supported` | The selection has syntax that is not on the allow-list, or the code is nested too deeply, so the tool has no proof that moving it is safe. |
| `too-many-parameters` | The new function would need more than 255 arguments, which Python 2.7 does not allow. |
| `truth-test-count-changes` | An operand of a condition would be tested for truth twice, and testing it can run code. |
| `unsupported-encoding` | The file is not UTF-8, Latin-1, or ASCII, and the tool cannot write other encodings safely. |
| `unsupported-line-break` | The file has a carriage return without a line feed, which Python and other tools count differently as a line. |
| `unsupported-scoping` | The scopes that CPython reports do not match the syntax tree, so it is not known what each name means. |
| `variable-name-taken` | The function, or code in it, already uses the name, and the new variable would take its place. |
| `vars-in-function` | The selection, or the function around selected statements, uses `vars` or `dir`, or a Python file of the workspace uses one as a value. In a new function these can give other variables. |
| `writes-lost-on-exception` | An exception could lose an assignment that later code reads: when the new function raises, it returns nothing, and the variable keeps its old value. |
| `yield-in-selection` | The selection contains `yield`, which would make the new function a generator. |
