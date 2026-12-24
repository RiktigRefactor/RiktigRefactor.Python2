# Extract Method

An expression or whole statements move into a new function of the module, and a call of it takes their place:

```python
def compute_tax(subtotal, rate):
    return subtotal * rate

def invoice(subtotal, rate):
    tax = compute_tax(subtotal, rate)
    return subtotal + tax
```

```shell
./run extract-method --workspace ~/shop --file order.py --selection-pattern 'tax = (subtotal \* rate)' --new-name compute_tax
```

- What is passed and returned, and what the selection may hold, is the same as for [Extract Non-capturing Lambda / IIFE](extract-iife.md).
- The function is always a function of the module, also for code in a method; `self` is passed like any other variable.
  So no subclass, metaclass, or `__getattr__` can see it.
- Statements with a `return` at the end of the function's body become `return compute_tax(...)`.
- It goes before the module's statement around the selection, and before the comments directly above that statement.
  A decorator, a metaclass, or a class body can call the code while that statement still runs.

## The name

The tool refuses rather than choose another name. The name must not be:

- a keyword, a builtin, a name that starts with two underscores, or one like `_Order__price`;
- one that unittest, nose, pytest, or IPython look up, such as `test_total` or `setUpModule`;
- anywhere in the file outside comments and strings, also as an attribute;
- in a string of the file that is code with the name, such as `"total"` or `"order.total"`;
- read from the module by another Python file, or in a string there that also names the module, or in a doctest;
- an attribute or a string anywhere, when the program gets modules by their names, as with `__import__`;
- anywhere in a Python file that CPython 2.7 cannot compile;
- `module.name` or `module:name` in a configuration or text file;
- that of a file or directory in the package, when the function goes into an `__init__.py`.

A star import copies the names that a module has when it runs, so the tool also refuses when:

- the module has a star import, unless it is of a single file of the workspace that does not have the name and has no star import itself;
- another file has a star import of the module, unless the name starts with an underscore and the module has no `__all__`, or the module has a plain `__all__` that does not list it.

Directories whose name starts with a dot, `site-packages` and `dist-packages`, and virtual environments are not searched.

## Code that finds the function by its name

The module gets a new global variable, and some code runs in another function than before.
So the tool also refuses when the function around the selection, or a function or class that it names, directly or through others in any Python file of the workspace:

- uses `eval`, `exec`, `execfile`, `input`, `compile`, or `sys.modules`;
- uses stack frames, tracebacks, or closures, which lead to namespaces: `sys._getframe`, the traceback of `sys.exc_info`, `inspect.stack`, `f_locals`, `tb_frame`, `gc.get_objects`, `func_globals`, and the like.
  `sys.exc_info` is accepted when the code uses only the type or the value, as in `sys.exc_info()[0]`, or puts the result in local variables and uses the traceback only as the last operand of `raise`.
  Passing the traceback on, as in `show(sys.exc_info())` or `traceback.format_exception(*sys.exc_info())`, is refused;
- imports `__main__`, or lists the names of an imported module, as in `vars(os)`;
- uses the module as a value;
- uses `globals`, `locals`, or `vars` in the module itself;
- gets a module by its name (`__import__`, `reload`, `importlib`, `imp`, `runpy`), when it or other code that is reached also lists the names of an object (`vars`, `dir`, `__dict__`).

A function inside another one counts as part of it.
Code that these names do not lead to is a [limitation](#limitations).
RiktigRefactor.Python refuses these for the whole workspace, for Python 3.

## Why behavior is preserved

1. The code behaves the same in a function that captures nothing, by the argument of [Extract Non-capturing Lambda / IIFE](extract-iife.md#why-behavior-is-preserved).
1. The function has the same module globals, and names that mean something else outside a class (`__x`) are refused.
1. The function exists before anything can call the code around the selection, and defining it only binds one new name.
1. Nothing in the workspace spells that name, and the tool refuses when the function around the selection leads to code that can reach its globals by a computed name.
1. The function still exists when the code runs.
   When the interpreter exits, CPython 2.7 sets global variables to `None` before it deletes the last objects.
   So the tool refuses when the selection is in code that runs then, or in a function that such code names, directly or through others, in any Python file of the workspace:
   a `__del__` method, a callback of a weak reference, or what a suspended generator runs when it is closed
   (a `finally` clause around a `yield`, or an `except` clause that catches `GeneratorExit`).
   A method is followed only as `self.name` within its class.
1. CPython 2.7 parses the result, and the tool checks that without the new function, and with the selection in place of the call, it is the original;
   and that every name is looked up as before.

## Limitations

Besides the [limitations of Extract Non-capturing Lambda / IIFE](extract-iife.md#limitations):

- Code that lists the names of the module, or computes the name, can see the function, as in `dir(order)`, `globals().keys()`, `inspect.getmembers(sys.modules["order"])`, or `eval`.
  Only names are followed from the function around the selection, so the tool does not notice such code elsewhere, in the same file or in another, or in a method.
- A file that the program runs with `execfile`, such as its settings, gives the program the new function too.
- A `__del__` method, a callback, or a suspended generator that reaches the function around the selection as an attribute of an object, as in `shop.close()`, or as a method that a subclass overrides, is not followed.
  When it runs because the interpreter exits, the call fails.
- Code that reads a stack frame or a traceback sees the new function and its variables.
  The tool does not notice a method that does so, as in `log.caller()`, a caller of the function that catches its exception, also when the function raises it with the traceback of another one, or a file that CPython 2.7 cannot compile.
- When a module is deleted from `sys.modules`, or replaced there as in `sys.modules[__name__] = Order()`, and nothing else refers to it, CPython 2.7 sets its global variables to `None`.
  Then a call of the code fails, because the new function is gone.
- A daemon thread could call the code when the function is gone.
  So could code that runs at exit in an installed package, or in a file that CPython 2.7 cannot compile.
- The code object of the function around the selection, run with other globals as `types.FunctionType(f.func_code, {})` does, does not find the new function.
- `execfile` with separate globals and locals defines functions that cannot find each other, so a call of the code fails.
- A Python script without a suffix or a `#!python` line is read as a text file, not as Python.
