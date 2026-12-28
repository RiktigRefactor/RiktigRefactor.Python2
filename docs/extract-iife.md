# Extract Non-capturing Lambda / IIFE

An expression becomes a `lambda` that is called at once:

```python
return (lambda subtotal, shipping: subtotal + shipping)(subtotal, shipping)
```

Whole statements become a nested function that is called once:

```python
def _extracted1(a):
    a += 1
    b = a * 2
    return a, b
a, b = _extracted1(a)
```

- The parameters are the local variables that the selection reads from outside.
  Globals and builtins are not passed.
- The function returns every variable that is certainly assigned when the selection ends.
- A variable that may keep its old value is passed too, and then also returned.
- Statements with a `return` must be the last of the function's body, outside every other statement.
  Then nothing is assigned back, and the call is `return _extracted1(...)`.
  In a generator, where Python 2.7 does not allow a value after `return`, the call is a statement of its own.

## Code that finds variables by name

The tool refuses when:

- a Python file of the workspace uses `eval`, `execfile`, `input`, `locals`, `vars`, or `dir` as a value, because any call may then be a call of it
  (a file that binds the name itself, as `input = raw_input` does, does not count);
- the selection uses one of these or `globals`, whatever the arguments are, or the function around selected statements does;
- the function, or one around it, has `exec` or `import *`: in Python 2.7 these can make any name a local variable;
- the selection can call code that reads `f_locals` (see [limitations](#limitations)).

These are the rules of [RiktigRefactor.Python](https://github.com/RiktigRefactor/RiktigRefactor.Python), with `input`, `execfile`, `exec`, and `import *` for what only Python 2.7 has.

## Why behavior is preserved

1. The call is where the selection was, and reading its arguments has no effect: each is certainly assigned.
1. The arguments are the same objects, and no other code can assign the variables while the function runs.
1. Later code finds every value it can read, because the function returned it.
   Where an exception could skip that, and code that runs afterwards reads the variable, the tool refuses:
   in the body of a `with`, or of a `try` with a `finally` clause or with an `except` clause that does more than return or raise.
1. When the selection has a `return`, no code of the function runs after it, so every path through it ends the function:
   with a value, with `None` at the end of the body, or with an exception.
   The new function gives the same, and `return` passes it on; a generator ends after its last statement anyway.
   A function or generator expression made earlier could still read a variable that the selection assigns; the tool refuses that.
1. The selection holds only syntax on an [allow-list](../tool/src/riktigrefactor_py2/function_body_syntax.py).
1. CPython 2.7 parses the result, and the tool checks that only the new function and its call were added,
   that every name is looked up as before, and that the new function captures nothing.

## Python 2.7 details

- A handled exception stays visible to `sys.exc_info()` and a bare `raise` until the function that handled it returns.
  So statements with `try`/`except` or `with` are refused when the function could still see it after them:
  the rest of the function, or a function that it names, directly or through others, has a bare `raise`, `sys.exc_info`, `traceback.print_exc`, `logging.exception`, or the like.
  In an `except` clause that does not hold the selection these see that clause's own exception, so there they are fine.
- The variable of a list comprehension is a variable of the function.
  Statements return it like any other variable; an expression is refused when other code may read it.
  Generator expressions and set and dict comprehensions have their own scope and are allowed.
- There is no `nonlocal`, so an inner function never assigns the variables of an outer one.
- A variable that is deleted anywhere in the function counts as possibly unassigned.

## Limitations

These are the [limitations of the specification](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/limitations.md), as they show here:

- An object may be freed earlier or later: when the new function returns.
  That includes a file that only a variable of the selection holds, when that variable cannot be returned.
- Equal numbers or strings in the new function and outside it may be different objects, so `is` may differ.
- Line numbers, tracebacks, and stack depth change.
- Code that reads the variables of its caller through a stack frame is found by following names:
  the tool refuses when the selection names a function or class that reads `f_locals`, directly or through others, in any Python file of the workspace.
  A function reached as an attribute of an object, as in `report.names()`, is not followed, and would see the variables of the new function.
- A method that is called on an object after the selection, as in `self.log_error()`, is not followed; if it reads `sys.exc_info()`, it no longer sees an exception that the selection handled.
- Code that finds `eval`, `locals`, or a stack frame by a computed name is not noticed.
- Of the other files of the workspace, only Python files that CPython 2.7 can compile are read, and only for code that can see the variables of its caller.
  Dot directories, `site-packages`, and virtual environments are not read.
- `warnings.warn` with a `stacklevel` counts one more function.
