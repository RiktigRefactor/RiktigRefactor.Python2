# Extract Variable

An expression is assigned to a new local variable just before its statement, and the variable takes its place:

```python
def total_cost(price, qty, shipping):
    subtotal = price * qty
    return subtotal + shipping
```

```shell
./run extract-variable --workspace ~/shop --file order.py --selection-pattern 'return (price \* qty)' --new-name subtotal
```

The expression must be in a function, in one of these places of a statement that starts its line:

- the value of an assignment, `return`, `yield`, or a statement that is only an expression;
- the right side of an augmented assignment, or an operand of `raise` or `print`;
- the condition of an `if`, the iterable of a `for`, or the first item of a `with`.

## Evaluation order

The new statement evaluates the expression before the rest of its statement.
So the tool refuses unless one of these holds:

- the statement evaluates nothing before the expression;
- everything it evaluates before the expression is stable;
- the expression is stable.

Evaluating a stable expression has no effect, cannot raise, and gives the same value whatever runs around it:

- a number, a string, `None`, or a tuple or list of stable expressions;
- a `lambda` without default arguments;
- a local variable that is certainly assigned, and that no list comprehension of the statement assigns;
- a variable of an outer function that never changes after the function exists;
- a builtin, or a global variable that a `def`, `class`, `import`, or simple assignment before the function assigns once,
  when nothing in the workspace can assign it from elsewhere.

In `shop.price(load())`, Python looks up `shop.price` first, and `load()` could replace it, so `load()` is refused.
In `show(load())` it is accepted when `show` is stable.

These could assign a global variable from elsewhere:

- in any Python file of the workspace: `eval`, `exec`, `execfile`, `input`, `compile`, `__import__`, `importlib.import_module`, `sys.modules`, or an import of `__main__`;
- the module used as a value in any file, as in `setattr(order, name, value)` or `reload(order)`, or an assignment such as `order.show = ...`;
- `globals`, `locals`, `vars`, or `import *` in the module itself;
- for a builtin, also an assignment to an attribute with that name, or a call of `setattr` or `delattr`, in any file;
- the name of the module, in a file that CPython 2.7 cannot compile.

In an `__init__.py`, a name that a submodule may have is not stable, because importing the submodule assigns it.

## The name

The tool refuses a name that the function, or code nested in it, already uses for a variable.
Attributes may have the same name.

## Code that lists the variables

The tool refuses when:

- the function uses `locals`, `vars`, `eval`, `exec`, `execfile`, `input`, `compile`, `import *`, or `dir` without an argument;
- a Python file of the workspace uses one of the builtins among these as a value;
- the function, or a function or class that it names, directly or through others in any Python file of the workspace, uses stack frames, tracebacks, or closures: `sys._getframe`, the traceback of `sys.exc_info`, `inspect.stack`, `f_locals`, `tb_frame`, `gc.get_objects`, and the like.
  `sys.exc_info` is accepted when the code uses only the type or the value, as in `sys.exc_info()[0]`, or puts the result in local variables and uses the traceback only as the last operand of `raise`.
  Passing the traceback on, as in `show(sys.exc_info())` or `traceback.format_exception(*sys.exc_info())`, is refused.
  A function inside another one counts as part of it.
- the selection is `sys.exc_info()` or `sys.exc_info()[2]`: a variable that has the traceback keeps every variable of the function alive.

RiktigRefactor.Python refuses the code that uses stack frames for the whole workspace, for Python 3.

## Why behavior is preserved

1. The expression is evaluated once, before and after.
   The tool refuses it after `and` or `or`, in a branch of a conditional expression, after the second operand of a chained comparison,
   in a lambda or comprehension, in the condition of a `while` or `elif`, and in an `assert`.
1. It is evaluated in the same function, so every variable means the same, also in a lambda that shares one.
1. The order of evaluation does not show, as above.
1. The assignment is in the same block, so the same handlers catch an exception.
1. Conditions such as `a and b` are refused where Python would test an operand for truth twice.
1. CPython 2.7 parses the result, and the tool checks that only the assignment and the variable were added,
   and that every other name is looked up as before.

## Python 2.7 details

- A dict evaluates each value before its key, and stores each item before it evaluates the next one.
- A call evaluates `*args` after the keyword arguments written behind it.
- `print a, b` prints `a` before it evaluates `b`.
- Part of a constant such as `(1000, 2)` is refused, because CPython shares the whole tuple.

## Limitations

- The variable keeps the value alive until the function ends or assigns it again.
  So a file is closed later, a `__del__` method runs later, and so does the `finally` of an unfinished generator.
  In `open(path, "w").write(text)`, extracting `open(path, "w")` leaves the text unwritten until then.
  When another variable of the function has the traceback of `sys.exc_info()`, the value stays alive after the function returns, until the garbage collector runs.
- Code outside the workspace that assigns a global variable is not noticed, and neither is a string that names one, as in `mock.patch("order.show")`, or a builtin that is replaced through a dictionary, as in `__builtins__[name] = value`.
- Line numbers change.
- Code that reads the variables of the function through a stack frame or a traceback also sees the new one.
  Only names are followed from the function, so the tool does not notice a method that does so, as in `report.names()`, a caller of the function that catches its exception, also when the function raises it with the traceback of another one, or a file that CPython 2.7 cannot compile.
- Code that finds `eval`, `locals`, or a stack frame by a computed name is not noticed.
- Only the selected occurrence is replaced.
