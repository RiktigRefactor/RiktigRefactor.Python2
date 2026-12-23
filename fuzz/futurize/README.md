# Fuzzing futurize stage 1

These scripts compare Python 2.7 programs before and after `futurize --stage1`.
They need CPython 2.7.18 with `future==1.0.0`.
Run them from a scratch directory, with `PY27` set to the interpreter.

- `gen.py DIR SEED COUNT` writes random programs into `DIR`.
- `compare.py ORIG NEW` compares bytecode, then behavior.
- `hand.py` writes hand-written cases into `h_orig/`; `hcmp.py` compares `h_orig/` with `h_new/`.
- `prune.py DIR` removes files that Python 2.7 does not compile.
- `corpus2.py DIR` compares a modernized copy of `Lib/` with `orig/`.

Results are in [docs/futurize-stage1.md](../../docs/futurize-stage1.md).
