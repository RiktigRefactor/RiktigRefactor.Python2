# Hazards

The answers of this repo to the specification's [hazard list](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/behavior-change-hazards.md), for Python 2.7 on CPython.

- **IIFE** is Extract Non-capturing Lambda / IIFE, **Method** is Extract Method, **Variable** is Extract Variable.
- Method moves the code as IIFE does, so an answer for IIFE also holds for Method unless Method has its own.
- A check is a function in `tool/src/riktigrefactor_py2/`; a case is a directory in `tests/cases/`.
- A limitation links the page that documents it, which names the entry of the specification's `limitations.md`.

## Which names mean what

### H-1: Capture, hiding and overloads

- IIFE: **Preserved.**
  The parameters have the names of the variables they copy, and `_extractedN` is a name that the file does not have (`_unused_function_name`).
  `verification.py` parses the result with CPython 2.7 and compares how every name is looked up (`_check_names`), and that the new function captures nothing.
  Cases: `extract-iife/statements/name-already-in-use`, `extract-iife/expression/private-name-mangling`.
  `_refuse_moved_declaration` refuses when only the selection makes a name a local variable and the call would not assign it, because the rest of the function would read a global.
  Case: `extract-iife/refusals/selection-holds-the-only-assignment-of-a-variable`.
- Method: **Refused.**
  `refuse_unusable_name` and `refuse_name_used_in_workspace` refuse a name that the file spells or that another file reads from the module, a builtin, and a keyword; `refuse_star_imports` refuses a name that a star import may bind or copy.
  Cases: `extract-method/refusals/name-is-a-global`, `name-is-a-builtin`, `name-is-a-keyword`, `name-is-a-local-around-the-call`, `another-file-imports-the-name-if-it-exists`, `another-file-star-imports-the-name`, `star-import-of-a-module-outside-the-workspace`.
- Variable: **Refused.**
  `_refuse_unusable_name` refuses a name that the function or code nested in it uses, also as a global.
  Cases: `extract-variable/refusals/name-shadows-a-global`, `name-captured-by-an-inner-function`, `name-is-a-parameter`, `name-declared-global`, `name-is-a-keyword`.
- Python 2.7 has no overloads, and no word that is a keyword only in some places.

### H-2: Choices made without a name

- **Cannot arise** for the choice itself: Python picks an operator, an iterator, a context manager, or a conversion from the object when the code runs, and the same code runs on the same objects.
- What the file selects stays selected, because the code stays in its file: `print` as a statement or a function, and `/` as classic or true division.
  Cases: `extract-iife/expression/print-function-from-future`, `true-division-from-future`, `classic-division`, `extract-method/expression/exact-division-of-the-file`.
- The call that IIFE and Method add unpacks a tuple that the new function made itself, which runs no code of the program.
- A truth test is such a choice (`__nonzero__`); its count is under H-7.

### H-3: Relationships that no reference names

- IIFE: **Cannot arise.** A lambda or a nested function is not an attribute of a class.
- Method: **Cannot arise.** The new function is always a function of the module, never a method, so it overrides nothing.
  Cases: `extract-method/methods/special-name-in-a-class`, `getattr-does-not-see-the-new-function`.
- Variable: **Cannot arise.** A local variable is no member.

### H-4: Names the language or runtime looks up by convention

- IIFE: **Cannot arise.** Nothing looks up a local variable called `_extractedN`.
- Method: **Refused.**
  `refuse_unusable_name` refuses names that start with two underscores, and names that unittest, nose, pytest, and IPython look up.
  Cases: `extract-method/refusals/name-is-a-test`, `function-becomes-a-del-method`, `name-is-a-mangled-name`, `name-is-a-submodule-of-the-package`.
  A name that a configuration file gives to a server as `module:name` is refused by `refuse_name_used_in_workspace`.
  A framework that lists the functions of a module is a [limitation](extract-method.md#limitations).
- Variable: **Refused.** `_refuse_unusable_name` refuses `None` and names that start with two underscores.
  Case: `extract-variable/refusals/name-is-none`.

### H-5: Binding at run time

- Local variables by name: **Refused.**
  `refuse_builtins_that_read_scopes` refuses `eval`, `input`, `execfile`, `locals`, `vars`, and `dir` in the selection or in the function around selected statements, and `refuse_code_that_lists` in the function for Variable.
  `refuse_names_added_at_run_time` refuses `exec` and `import *` in the function.
  `refuse_builtins_as_values` refuses when any Python file of the workspace uses one of the builtins as a value.
- Stack frames: **Refused** where names lead to them.
  For IIFE, `refuse_frame_inspection_reached_from` follows names from the selection to code that reads `f_locals`; a method that reads them is a [limitation](extract-iife.md#limitations).
  For Method and Variable, `refuse_frames_reached_from_function_around` follows names from the whole function to code that uses frames, tracebacks, or closures.
  `may_pass_the_traceback_on` tells which uses of `sys.exc_info` count.
  A method that does, or a caller that reads a traceback, is a limitation of [Method](extract-method.md#limitations) and [Variable](extract-variable.md#limitations).
  Cases: `extract-iife/refusals/frames-read-through-two-helpers-of-other-files`, `extract-iife/expression/limitation-frames-read-by-a-method`, `extract-method/refusals/another-file-reads-frames`, `exception-information-gives-frames`; `extract-method/expression/exception-information-used-by-other-code`, `function-raises-again-with-the-traceback`, `limitation-name-of-the-caller-read-by-a-method`, `limitation-traceback-read-by-the-caller`, `limitation-traceback-raised-again-read-by-the-caller`; `extract-variable/refusals/exception-information-gives-frames`, `another-file-lists-the-variables-of-its-caller`; `extract-variable/expression/exception-information-used-by-other-code`, `function-raises-again-with-the-traceback`, `limitation-frames-read-by-a-method`, `limitation-traceback-read-by-the-caller`, `limitation-traceback-raised-again-read-by-the-caller`.
  Cases: `extract-iife/refusals/eval-reads-a-local`, `exec-adds-a-local`, `locals`, `eval-under-another-name`, `eval-under-another-name-in-another-file`, `frame-inspection-by-a-helper`, `frame-inspection-by-a-helper-in-another-file`, `star-import-in-the-function`, `extract-variable/refusals/locals-shows-the-new-variable`.
- Global variables, Method: **Refused.**
  The new function is found through a global variable each time it is called.
  `refuse_dynamic_access_to_globals` follows names from the whole function, and refuses when they lead to code that can reach the globals of the module by a computed name.
  Such code elsewhere is a [limitation](extract-method.md#limitations).
  `refuse_code_that_runs_at_exit` refuses when the variable may already be `None`: in `__del__`, a callback of a weak reference, or a clause that a suspended generator runs when it is closed, and in what they name.
  A method that they reach through an object is a [limitation](extract-method.md#limitations), as a method that reads frames is.
  Cases: `extract-method/refusals/function-lists-the-names-of-its-module`, `helper-in-another-file-lists-the-names-of-the-module`, `helper-lists-the-global-variables`, `function-passes-its-module-to-other-code`, `del-method-runs-at-exit`, `function-called-by-del-in-another-file-runs-at-exit`, `generator-that-goes-on-after-it-is-closed`; `extract-method/expression/limitation-del-method-calls-the-method-of-a-subclass`, `limitation-suspended-generator-calls-a-method`, `limitation-weak-reference-callback-calls-a-method`.
  Cases of code that the function does not name: `extract-method/expression/limitation-module-namespace-is-listed`, `limitation-module-is-found-through-sys-modules`, `limitation-another-file-uses-sys-modules`, `limitation-another-file-evaluates-code`, `limitation-module-is-used-as-a-value`, `limitation-module-comes-from-a-string`, `limitation-file-is-run-as-configuration`, `limitation-file-is-run-with-separate-locals`, `limitation-module-is-replaced-in-sys-modules`.
- Global variables, Variable: **Refused.**
  `Stability` takes a global or a builtin as stable only when no code of the workspace that the tool can follow assigns it again.
  A builtin that is replaced through a dictionary, and `mock.patch` with a string, are [limitations](extract-variable.md#limitations).
  Cases: `extract-variable/refusals/global-function-replaced-by-another-module`, `builtin-replaced-through-its-module`, `builtin-in-a-file-with-a-star-import`, `computed-attribute-name-in-another-module`, `importing-a-submodule-replaces-the-function`; `extract-variable/expression/limitation-builtin-replaced-through-the-builtins-dictionary`.
- Attributes: **Preserved.** No refactoring changes an attribute or the object it is looked up on; the order of the lookups is under H-7.
- Code outside the workspace, and a name computed for `getattr` to find `eval`, are a [limitation](extract-iife.md#limitations).

### H-6: Names in strings

- IIFE: **Cannot arise** beyond H-5: only `eval`, `locals`, and frames resolve the name of a local variable.
- Method: **Refused.** `refuse_unusable_name` and `refuse_name_used_in_workspace` refuse a name in a string that is code or that also names the module, or `module.name` or `module:name` in a configuration file.
  Cases: `extract-method/refusals/name-is-in-a-string`; `extract-method/names/mentioned-only-in-comments` and `in-a-sentence-of-a-string` show what is allowed.
- Variable: **Refused**, as IIFE. Case: `extract-variable/refusals/locals-shows-the-new-variable`.
- A name computed at run time is a [limitation](extract-method.md#limitations).

## What is evaluated

### H-7: Order and count

- IIFE: **Preserved.**
  The call is where the selection was, and its arguments are local variables that are certainly assigned (`names_assigned_before`), so reading them does nothing.
  A `return` is allowed only in statements that end the function's body, so nothing that it skipped before runs now.
  Cases: `extract-iife/statements/return-on-every-path-at-the-end-of-the-function`, `return-on-some-paths-at-the-end-of-the-function`, `return-from-a-try-statement`; `extract-iife/refusals/return`, `return-at-the-end-of-a-loop-body`; `extract-method/statements/return-at-the-end-of-a-method`.
  `refuse_changed_truth_tests` refuses where an operand would be tested for truth twice.
  Cases: `extract-iife/refusals/condition-tested-twice`, `operand-of-or-tested-twice`, `part-of-a-chained-comparison`, `unassigned-on-one-path`; `extract-iife/expression/operand-of-short-circuit-in-condition`.
- Variable: **Refused.**
  `evaluated_before` lists what the statement evaluates before the selection, in the order of CPython 2.7, and `Stability` must find that or the selection stable.
  Cases: `extract-variable/refusals/call-before-the-selection`, `method-looked-up-before-its-argument`, `global-read-before-the-selection-changes-it`, `augmented-attribute`, `key-evaluated-after-its-value`, `key-hashed-before-the-next-item`, `starred-argument-evaluated-after-a-keyword`, `value-printed-before-the-selection`, `index-of-an-assignment-target`, `possibly-unbound-local`, `list-comprehension-assigns-a-variable-read-before`.

### H-8: Arguments that are not always evaluated

- IIFE: **Preserved.** The whole selection is evaluated when and as often as before, because the call replaces it in place.
  Case: `extract-iife/expression/operand-of-short-circuit-in-condition`.
- Variable: **Refused.** `evaluated_before` refuses a selection after `and` or `or`, in a branch of a conditional expression, later in a chained comparison, in a lambda, a default argument, a comprehension, the condition of a `while` or `elif`, and an `assert`.
  Cases: `extract-variable/refusals/right-operand-of-and`, `branch-of-a-conditional-expression`, `later-operand-of-a-chained-comparison`, `inside-a-lambda`, `inside-a-generator-expression`, `inside-a-list-comprehension`, `while-condition`, `elif-condition`, `assert-is-left-out-when-optimized`, `default-of-a-lambda-after-and`.

### H-9: Constants

- **Refused.** CPython 2.7 computes operators over literals when it compiles, and shares a tuple of literals as one object.
  `refuse_part_of_constant` refuses a part of such a constant; a whole constant is still computed once, in the new function.
  Case: `extract-iife/expression/shared-tuple`.
  Cases: `extract-iife/refusals/constant-in-a-shared-tuple`, `extract-variable/refusals/part-of-a-shared-constant`.
- A string that is the first statement of a function is its docstring; `_refuse_docstring` refuses to move it, and `extract_method` to make one.
  Cases: `extract-iife/refusals/docstring`, `extract-method/refusals/docstring`, `extract-variable/refusals/docstring-that-shares-its-line`.
- Nothing else depends on an expression being constant: Python 2.7 has no constant declarations and no `match`.

### H-10: Arithmetic context

- **Cannot arise.** Python 2.7 has no checked context, and integers do not overflow.
  What `/` means is chosen for the whole file (H-2), and the context of `decimal` belongs to the thread, which stays the same.

## Which object

### H-11: Copies of values

- IIFE: **Refused.**
  A parameter is a copy of the variable, which holds a reference to the same object.
  The copy shows only when the variable is assigned while both exist: `_refuse_if_value_can_change` and `_variables_of_inner_functions` refuse a variable that an inner function or generator expression shares and that is assigned at another time.
  Every variable that the selection assigns and later code reads is returned (`flow_of_statements`).
  After a `return` nothing is assigned back, and only an inner function could still read the variable, which is refused in the same way.
  Cases: `extract-iife/refusals/closure-reads-a-variable-assigned-before-return`, `extract-method/refusals/closure-reads-a-variable-assigned-before-return`.
  Cases: `extract-iife/refusals/closure-sees-a-later-assignment`, `closure-made-in-a-loop`, `generator-expression-sees-a-later-assignment`, `outside-closure-reads-the-written-variable`, `outer-generator-changes-a-variable-meanwhile`, `variables-of-a-loop-shared-by-closures`, `list-comprehension-leaks-its-variable`, `list-comprehension-variable-read-by-the-next-iteration`; `extract-iife/expression/list-comprehension`, `extract-iife/statements/list-comprehension-assigns-a-variable-read-later`, `conditional-write-passes-the-old-value`, `write-in-one-branch-is-passed`.
- Variable: **Preserved.** The variable holds the same object that the expression gave, and nothing else can assign it.
  Case: `extract-variable/expression/lambda-sees-a-later-assignment`.

### H-12: Identity of objects and functions

- **Preserved** for what the selection creates: it creates each object, lambda, and generator as often as before, and Variable keeps the one object.
  A constant that CPython shares within a function is refused under H-9.
- Whether two equal numbers or strings are one object is a [limitation](extract-iife.md#limitations): Python does not promise it.

### H-13: Lifetime

- `with` statements: **Preserved.** A `with` moves whole, and the new function returns at once after it.
- IIFE: **Preserved** for a variable that is certainly assigned: it is returned, so its object lives as long as before.
  Cases: `extract-iife/statements/file-stays-open-until-the-function-ends`, `object-of-a-variable-that-may-be-assigned-again-lives-on`.
  An object held only by a variable that may be unassigned at the end of the selection and before it, such as the variable of a `for`, is freed when the new function returns: a [limitation](extract-iife.md#limitations).
- Variable: a [limitation](extract-variable.md#limitations): the new variable keeps the value alive until the function ends.
  When another variable has the traceback of `sys.exc_info()`, the value stays alive until the garbage collector runs; a selection that has the traceback itself is **refused** by `_refuse_traceback`.
  Cases: `extract-variable/expression/limitation-variable-with-a-traceback-keeps-the-new-one-alive`, `extract-variable/refusals/variable-would-have-a-traceback`.
  The specification lets Extract Variable document this.

## When things run

### H-14: Initialization of the types or modules involved

- IIFE and Variable: **Cannot arise.** They are refused outside a function, and an `import` in the selection runs where it did.
  Cases: `extract-iife/refusals/module-level`, `class-body`, `extract-variable/refusals/module-level`, `class-body`; `extract-iife/statements/import-used-later`.
- Method: **Preserved.**
  The `def` goes before the module's statement around the selection, so it exists before a decorator, a metaclass, or a class body can call the code, and running it only binds a name that nothing uses.
  Cases: `extract-method/place/decorator-calls-the-function`, `default-argument-calls-a-lambda`, `after-the-future-import`, `extract-method/methods/metaclass-calls-the-method-while-the-class-is-made`.
  When the interpreter exits, CPython 2.7 clears the module, which is refused under H-5.

### H-15: Failure

- IIFE: **Refused.**
  `_refuse_lost_writes` refuses when an exception would lose an assignment that code after a handler reads.
  `refuse_visible_exception_state` refuses when code that follows, or a function that it names, reads an exception that the selection handled, which Python 2 keeps until the function returns.
  A method that reads it is a [limitation](extract-iife.md#limitations).
  A variable that may be unassigned is not passed (`_possibly_unbound`), so no `UnboundLocalError` is added or moved.
  Cases: `extract-iife/refusals/write-lost-when-an-exception-is-caught`, `write-lost-when-with-swallows`, `write-lost-to-the-value-that-a-handler-returns`, `write-lost-to-an-outer-handler`, `handled-exception-stays-visible`, `helper-reads-a-handled-exception`, `exception-swallowed-by-with-stays-visible`, `bare-raise-after-a-handled-exception`, `unassigned-after-with-that-swallows`, `conditional-write-of-an-unassigned-variable`; `extract-iife/statements/re-raise-in-an-except-clause`, `handled-exception-that-nothing-reads`, `later-except-clause-reads-its-own-exception`, `limitation-method-reads-a-handled-exception`, `last-assignment-in-a-try`, `writes-before-handlers-that-only-return`, `writes-in-an-except-clause`.
- Method: as IIFE, and a call of the new function cannot fail by itself: its name is refused unless it is free (H-1), and more than 255 arguments are refused (`_checked_flow`).
  Cases: `extract-method/refusals/name-is-a-global-that-may-be-missing`, `extract-method/statements/raises`.
- Variable: **Preserved.** The assignment is in the same block, so the same handlers catch an exception, and it is raised at the same point of the effects by H-7.
  Cases: `extract-variable/statement/exception-reaches-the-same-handler`, `extract-variable/refusals/global-function-that-may-not-exist-yet`.
- A deeper stack reaches the recursion limit sooner: a [limitation](extract-iife.md#limitations).

### H-16: Suspension and concurrency

- IIFE: **Refused.** `refuse_unsupported_syntax` refuses `yield` in the selection, so the code is never suspended inside the new function.
  Beside a `return` in a generator, the call is the last statement: `extract-iife/statements/return-in-a-generator`, `extract-method/statements/return-in-a-generator`, `extract-iife/refusals/yield-and-return-at-the-end-of-the-function`.
  Cases: `extract-iife/refusals/yield`, `yield-expression`; `extract-iife/expression/generator-function`, `extract-method/statements/beside-a-generator-that-does-not-call-it`.
- Variable: **Preserved.** The value is computed before the statement in both programs, and a `yield` before the selection is not stable (H-7).
  Cases: `extract-variable/statement/yield`, `extract-variable/refusals/yield`.
- A variable that a generator or another function shares is under H-11.
  Another thread that races on a local variable is a limitation of the specification.

## Where code lives

### H-17: Access, linkage and scope of the new place

- IIFE: **Preserved.** The new function is nested where the selection was, so `__x` names are mangled as before, and class bodies are refused.
  Cases: `extract-iife/expression/private-name-mangling`, `two-spellings-of-a-private-name`, `extract-iife/refusals/class-body`.
- Method: **Refused.** `refuse_private_names` refuses a `__x` name in a selection inside a class; a variable of an outer function is passed only if it never changes.
  Cases: `extract-method/refusals/private-attribute`, `private-global-in-a-nested-function`; `extract-method/expression/variable-of-an-outer-function`, `generator-expression-in-a-class-body`.
- The new code stays in its file, so `from __future__` imports and the encoding apply as before.
  Cases: `extract-iife/expression/latin-1-file`, `byte-order-mark`.
- Variable: **Cannot arise.** The expression stays in its function.

### H-18: Attributes and markers tied to a declaration

- **Cannot arise** for decorators: the new function has none, and the decorated function keeps its own.
  A selection in a decorator is refused where the result would not compile.
  Case: `extract-iife/refusals/decorator`.
- A `global` declaration belongs to a function: `_variables_bound` refuses a selection that assigns a global variable.
  Cases: `extract-iife/refusals/global-variable-is-assigned`, `extract-variable/refusals/augmented-global`.

### H-19: Code the tool does not see in this configuration

- Python 2.7 has no conditional compilation; code under `if sys.platform` or `if __debug__` is parsed like any other.
  `python -O` leaves out `assert`, where Variable refuses.
  Case: `extract-variable/refusals/assert-is-left-out-when-optimized`.
- A Python file that CPython 2.7 cannot compile is read as text: **Refused** when it has the new name.
  For Variable, a global is not stable when it has a name that gives globals.
  For Method, code in it that can reach globals or frames is a [limitation](extract-method.md#limitations).
  Its code that runs at exit is a [limitation](extract-method.md#limitations).
  A file that is not Python is searched for `module.name` only.
- Dot directories, `site-packages`, `dist-packages`, and virtual environments are not read, and neither is a Python script without a suffix or a `#!` line: a [limitation](extract-method.md#limitations).

### H-20: Where code runs, seen from inside

- Stack frames: H-5.
- A docstring, which `__doc__` shows: **Refused** (H-9).
- Line numbers, tracebacks, stack depth, the name of the new function in a traceback or a log record, and `warnings.warn` with a `stacklevel` are [limitations](extract-iife.md#limitations).
- Python 2.7 has no caller information that the compiler takes from the source text.
