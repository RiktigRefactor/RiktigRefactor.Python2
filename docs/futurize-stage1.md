# How safe is futurize stage 1?

It is not safe enough to run unchecked.
Tested on 2026-12-23 with `future` 1.0.0 on CPython 2.7.18.

## Breaks found

Each was seen by running code before and after.

| Fixer | What goes wrong |
|---|---|
| `raise` | Adds `from future.utils import raise_`, a third-party dependency, also to `os.py`, so the interpreter cannot start |
| `raise` | `raise E, v, None` becomes `.with_traceback(None)`, which 2.7 lacks |
| `types` | `types.ClassType` becomes `type`, so old-style classes are no longer matched; `abc` breaks |
| `types` | `types.StringTypes` becomes `(str,)`, so `unicode` is no longer matched |
| `intern` | `intern(x)` becomes `sys.intern(x)`, which 2.7 lacks |
| `has_key` | A class with `has_key` but no `__contains__` raises `TypeError` |
| `next_call` | `obj.next()` becomes `next(obj)`: fails for a `next` set on a new-style instance or by `__getattr__`, and for a local named `next` |
| `xreadlines` | Drops a user's own `xreadlines` method |
| `funcattrs`, `methodattrs` | Renames any attribute called `func_name`, `func_code`, `im_func` and so on |
| `renames` | `from sys import maxint` is renamed but uses of `maxint` are not |
| `numliterals` | `1L` becomes `1`, which changes the type and `repr` |
| `exitfunc` | Assigning `sys.exitfunc` twice now runs both functions |
| print | `print >>f, x,` writes a space instead of a newline when `f` is `None`; `print()` prints an empty line instead of `()` |
| print | `print "x", f()` evaluates `f()` before writing `x` |
| print future import | Leaks into `compile()` of source strings, so `print 1` in a string is a `SyntaxError` |
| placement | Puts `from __future__` in the wrong place in `modulefinder.py`, which then does not compile |
| parser | Cannot parse the valid `test/test_grammar.py` |

A file with an unknown coding cookie stops the whole run, and with `-j2` the run hung.

## Standard library

`Lib/` without the files that 2.7 rejects, all stage 1 fixers:

- 743 of 1600 files changed; 72 of them kept the same bytecode.
- 154 files gained a dependency on `future`.
- 3 files no longer compiled.

The original tests, run against the library modernized without the `raise` and `types` fixers, failed in 34 more modules than with the unchanged library.
Not every failure was traced to a cause; some tests inspect source text or docstrings.

## Bytecode check

With only `except`, `exec`, `ne`, `numliterals`, `paren`, `repr` and `ws_comma`, 691 files changed, 563 kept the same bytecode, 127 differed and 1 no longer compiled.
So a tool can keep a file only when its bytecode is unchanged.

## Issue tracker

The search was partial: issue lists could not be read.
Related reports are [#455](https://github.com/PythonCharmers/python-future/issues/455) (`raise` wraps an exception again) and [#545](https://github.com/PythonCharmers/python-future/issues/545) (wrong relative import).
These two were read as page summaries and not reproduced here.
