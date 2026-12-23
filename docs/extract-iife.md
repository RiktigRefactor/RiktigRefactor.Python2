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
- A variable that may keep its old value is passed too.

## Why behavior is preserved

1. The call is where the selection was, and reading its arguments has no effect: each is certainly assigned.
1. The arguments are the same objects, and no other code can assign the variables while the function runs.
1. Later code finds every value it can read, because the function returned it.
   Where an exception could skip that, the tool refuses.
1. The selection holds only syntax on an [allow-list](../src/riktigrefactor_py2/function_body_syntax.py).
1. CPython 2.7 parses the result, and the tool checks that only the new function and its call were added,
   that every name is looked up as before, and that the new function captures nothing.

## Python 2.7 details

- A handled exception stays visible to `sys.exc_info()` and a bare `raise` until the function that handled it returns.
  So statements with `try`/`except` or `with` must be the last of their function.
- The variable of a list comprehension is a variable of the function, so list comprehensions are refused.
  Generator expressions and set and dict comprehensions have their own scope and are allowed.
- There is no `nonlocal`, so an inner function never assigns the variables of an outer one.
- A variable that is deleted anywhere in the function counts as possibly unassigned.

## Limitations

These are the [limitations of the specification](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/limitations.md), as they show here:

- An object may be freed earlier or later: when the new function returns.
  That includes a file that only a variable of the selection holds, when that variable cannot be returned.
- Equal numbers or strings in the new function and outside it may be different objects, so `is` may differ.
- Line numbers, tracebacks, and stack depth change.
- Code that finds `eval`, `locals`, or a stack frame by a computed name is not noticed.
- Of the other files of the workspace, only Python files are read, and only for code that can see the variables of its caller:
  stack frames, and `eval` and the like used as a value.
  Dot directories, `site-packages`, and virtual environments are not read.
- `warnings.warn` with a `stacklevel` counts one more function.
