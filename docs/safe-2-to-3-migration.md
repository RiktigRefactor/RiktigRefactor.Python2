# Safe Python 2 to 3 migration

Your organization has important code in Python 2.7.
You want to migrate to something still supported by the vendor.
But every time your engineers take a swing at this problem, it is very expensive, and they worry that they will inadvertently introduce defects due to subtle hazards in the transition.
The cost and risk of this change are just too high; at the same time, you can’t just delete the whole thing because it’s too important for your organization to just let it go.
There is a way through: use safe refactorings to get the code under test, then migrate with those tests as a safety net.

## What “safe” means

A migration step is “safe” when the program behaves the same for every input: same results, same side effects in the same order, same exceptions, etc.
This is the [RiktigRefactor definition](https://github.com/RiktigRefactor/RiktigRefactor.Spec/blob/main/correctness-and-refusal-principles.md).
Tests must not be required, because the code may have none.
A tool that cannot prove a change safe refuses it and says why.

## Approach: make it testable, then migrate

Untested, untestable code is the main obstacle.
Safe refactorings make a function testable without needing tests first.

1. On 2.7, refactor until the function can be called from a test.
1. Write tests that record what it does now.
1. Modernize the code toward Python 3, using both migration tools and direct edits, protected by tests.

Step 1 relies on RiktigRefactor, because no tests exist yet.
Later steps can rely on the tests for safety.

## Getting code under test, step by step

Move the logic you want to test into its own function, and leave the I/O and other dependencies behind.
For example, this function can’t be tested without a real file and captured output:

```python
def report(path):
    rows = open(path).read().splitlines()
    total = 0
    for row in rows:
        total += int(row.split(",")[1]) / 2
    print "Total:", total
```

Select from `total = 0` through the end of the loop, and apply [Extract Method](https://github.com/RiktigRefactor/RiktigRefactor.Spec/blob/main/refactorings/extract-method.md) with the name `compute_total`:

```python
def compute_total(rows):
    total = 0
    for row in rows:
        total += int(row.split(",")[1]) / 2
    return total

def report(path):
    rows = open(path).read().splitlines()
    total = compute_total(rows)
    print "Total:", total
```

Now a test can record what the code does today, on 2.7:

```python
assert compute_total(["a,3", "b,5"]) == 3
```

The steps in general:

1. Pick the logic worth testing: calculations, parsing, decisions.
1. If I/O, a clock call, a global access, or another dependency sits inside it, use Extract IIFE and [Extract Variable](https://github.com/RiktigRefactor/RiktigRefactor.Spec/blob/main/refactorings/extract-variable.md) to move it out of the way.
1. Use Extract Method on the statements that remain.
1. Write tests for the new method.

[Extract IIFE](https://github.com/RiktigRefactor/RiktigRefactor.Spec/blob/main/refactorings/extract-iife.md) and Extract Variable are what break the dependencies, anywhere in a function.
Extract Method then moves the code to where a test can call it.

This works even with side effects.
The call sits where the code was, so everything happens in the same order and the same number of times.
I/O can stay inside: if a file or connection is a local, it becomes a parameter, and a test can pass in a fake.

Limits:

- Globals the logic reads stay globals, so tests must set them up.
  Alternatively, treat them like I/O and use Extract IIFE to bring them in as well.
- A selection that `return`, `break`, `continue` or `yield` would leave is refused.
  For control flow like this, first move the dependencies out of the way, then extract the rest of the method, as in the steps above.

## Hazards

Existing migration tools can change behavior.
In [tests of futurize stage 1](https://github.com/RiktigRefactor/RiktigRefactor.Python2/blob/main/docs/futurize-stage1.md) (`future` 1.0.0, CPython 2.7.18), it was not safe to run unchecked.
Examples:

| Change | What goes wrong |
| --- | --- |
| `1L` becomes `1` | Type and `repr` change |
| `obj.next()` becomes `next(obj)` | Fails for some objects that define `next` unusually |
| `print "x", f()` becomes a function call | `f()` now runs before `x` is written |
| `intern(x)` becomes `sys.intern(x)` | 2.7 has no `sys.intern` |

## Role of RiktigRefactor

[RiktigRefactor.Python2](https://github.com/RiktigRefactor/RiktigRefactor.Python2) is written in Python 3, while CPython 2.7 parses and verifies the code being changed.

Its first refactorings (Extract IIFE, Extract Method, Extract Variable) are for making functions testable: separate the logic from what blocks a test, such as I/O.

A bytecode check helps with rewrites: keep a file only when its compiled bytecode is unchanged.
