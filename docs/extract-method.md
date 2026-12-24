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
- anywhere in the file outside comments, also as an attribute or a word in a string;
- anywhere in another Python file of the workspace outside comments, or as `module.name` or `module:name` in a configuration or text file;
- that of a file or directory in the package, when the function goes into an `__init__.py`.

Directories whose name starts with a dot, `site-packages` and `dist-packages`, and virtual environments are not searched.

## Code that finds the function by its name

The module gets a new global variable, so the tool also refuses when the module has a star import, or a Python file of the workspace:

- uses `eval`, `exec`, `execfile`, `input`, `compile`, or `sys.modules`;
- uses stack frames, tracebacks, or closures, which lead to namespaces: `sys._getframe`, `sys.exc_info`, `inspect.stack`, `f_locals`, `tb_frame`, `gc.get_objects`, `func_globals`, and the like;
- imports `__main__`, or lists the names of an imported module, as in `vars(os)`;
- uses the module as a value;
- gets a module by its name (`__import__`, `reload`, `importlib`, `imp`, `runpy`), when some file also lists the names of an object (`vars`, `dir`, `__dict__`).

The module itself may not use `globals`, `locals`, or `vars`.
RiktigRefactor.Python refuses the same for Python 3.

## Why behavior is preserved

1. The code behaves the same in a function that captures nothing, by the argument of [Extract Non-capturing Lambda / IIFE](extract-iife.md#why-behavior-is-preserved).
1. The function has the same module globals, and names that mean something else outside a class (`__x`) are refused.
1. The function exists before anything can call the code around the selection, and defining it only binds one new name.
1. Nothing in the workspace spells that name, and a file that can reach its globals by a computed name is refused.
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

- Code in another file that lists the names of the module, or computes the name, can see the function.
- A `__del__` method, a callback, or a suspended generator that reaches the function around the selection as an attribute of an object, as in `shop.close()`, or as a method that a subclass overrides, is not followed.
  When it runs because the interpreter exits, the call fails.
- A daemon thread, or a module that is deleted from `sys.modules`, could call the code when the function is gone.
  So could code that runs at exit in an installed package, or in a file that CPython 2.7 cannot compile.
- The code object of the function around the selection, run with other globals as `types.FunctionType(f.func_code, {})` does, does not find the new function.
- `execfile` with separate globals and locals defines functions that cannot find each other.
- A Python script without a suffix or a `#!python` line is read as a text file, not as Python.
