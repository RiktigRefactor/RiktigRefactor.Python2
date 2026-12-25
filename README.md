# RiktigRefactor.Python2

Behavior-preserving refactorings for Python 2.7 code.
When the tool cannot prove that a change is safe, it refuses and says why.

This implements the [RiktigRefactor specification](https://github.com/RiktigRefactor/riktigrefactor.spec) for CPython 2.7.18.
Use [RiktigRefactor.Python](https://github.com/RiktigRefactor/RiktigRefactor.Python) for Python 3.

| Refactoring | Status |
|---|---|
| [Extract Non-capturing Lambda / IIFE](docs/extract-iife.md) | In development |
| [Extract Method](docs/extract-method.md) | In development |
| [Extract Variable](docs/extract-variable.md) | In development |

This list is short on purpose; RiktigRefactor.Python has more refactorings.

See [Safe Python 2 to 3 migration](docs/safe-2-to-3-migration.md) for how these help move code to Python 3.
[Hazards](docs/hazards.md) answers the specification's list of ways a refactoring can change behavior.

## Use

The tool runs on Python 3.10 or later, and needs CPython 2.7.18 to read your code.
Give its path with `--python2`, or set `RIKTIG_PYTHON2`; otherwise the tool uses `python2.7` from the `PATH`.
`./run` uses the one that [mise](https://mise.jdx.dev/) installs for this repository.

```shell
./run extract-iife --workspace ~/shop --file order.py --range 12:5-14:20
./run extract-iife --workspace ~/shop --file order.py --selection-pattern 'return (price \* qty)' --apply
./run extract-method --workspace ~/shop --file order.py --range 12:5-14:20 --new-name add_tax
./run extract-variable --workspace ~/shop --file order.py --range 12:12-12:23 --new-name subtotal
```

- Lines and columns start at 1, and the end of a range is exclusive.
- Without `--apply`, the command only shows a diff.
- `--json` prints the result in the [shared protocol](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/request-and-result-protocol.md).
- `--commit-message` also gives a [commit message](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/commit-message-generation.md) in Arlo's Commit Notation, after the diff, or in the result with `--json`.
- `--selection-pattern` checks the range, or finds it when there is no `--range`.
- The exit code is 0 on success, 1 on a [refusal](docs/refusal-codes.md), and 2 on an error.
- `./run mcp` runs an [MCP server](docs/mcp.md) for AI agents.
- `./run explain-refusal CODE` says what a refusal means and what to do next.

## Build and test

`./build-and-test` runs everything, on Linux and Windows.
It needs [mise](https://mise.jdx.dev/) and git; run `mise trust` once, then `mise install` provides Python 3 and CPython 2.7.18.

- On Linux, CPython 2.7.18 is built from source, which needs make, a C compiler, and the development headers of the libraries that Python uses.
- On Windows, it needs Git for Windows; `build-and-test.cmd`, `run.cmd` and `tidy-code.cmd` run the same scripts from CMD.
