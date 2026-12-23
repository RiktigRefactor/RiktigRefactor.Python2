# AGENTS.md

Refactorings for Python 2.7 code on CPython.
The specification is the source of truth: <https://github.com/RiktigRefactor/riktigrefactor.spec>

## Architecture

- The tool runs on Python 3 and edits the source.
- CPython 2.7 parses the code under refactoring, and reports its syntax tree, scopes and positions as JSON.
- CPython 2.7 also verifies the result.
- Never parse the code under refactoring with Python 3.

## Working rules

- Think before coding. State assumptions, surface tradeoffs, push back when warranted.
- Simplicity first. Minimum code that solves the problem. Nothing speculative.
- Surgical changes. Touch only what you must. Clean up only your own mess.
- Goal-driven execution. Define success criteria. Loop until verified.
