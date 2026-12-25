# MCP server

`riktig-py2 mcp` runs an [MCP](https://modelcontextprotocol.io/) server on stdin and stdout until its input ends.
The specification's [MCP section](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/library-cli-mcp-and-editor-interfaces.md#mcp) says what it does; this page says what is particular to this tool.

From a clone of this repository, `run` starts it, as here for Claude Code:

```shell
claude mcp add riktig-py2 -- ~/RiktigRefactor.Python2/run mcp
```

It needs CPython 2.7.18, found as for [the command line](../README.md#use): `mcp --python2 PATH`, `RIKTIG_PYTHON2`, or `python2.7` on the `PATH`.
`run` uses the one that mise installs.

## Tools

| Tool | What it does |
|---|---|
| `extract_iife` | [Extract Non-capturing Lambda / IIFE](extract-iife.md) |
| `extract_method` | [Extract Method](extract-method.md) |
| `extract_variable` | [Extract Variable](extract-variable.md) |
| `explain_refusal` | says what a [refusal code](refusal-codes.md) means and what to do next |
| `list_refactorings` | lists the refactorings |

- `workspace` is the project's root directory, and `apply: true` writes the file.
- Every refactoring is experimental, so it needs `"experimental": true` in `options`.
  The command line does not ask for that yet.
- A successful result always has the [commit message](https://github.com/RiktigRefactor/riktigrefactor.spec/blob/main/commit-message-generation.md) in `commit`.
- Selection markers in files are not read.
- There is no `batch` tool, because this tool has no batch mode.

## Protocol

- It serves protocol version 2026-07-28, where each request has its version and capabilities in `_meta`, and 2025-11-25, which starts with `initialize`.
  A client that asks `initialize` for another version gets 2025-11-25.
- It uses only Python's standard library, like the rest of the tool.
