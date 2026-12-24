# Updating dependencies

Dependabot updates `requirements-dev.txt` and the GitHub Actions, and [a workflow](.github/workflows/dependabot-auto-merge.yml) merges its pull requests once every check has passed.
These are updated by hand:

- Python 3: its version in `.mise.toml`, then run `mise lock`.
- mise in CI: `version` of `jdx/mise-action` in `.github/workflows/build-and-test.yml`.
- CPython 2.7.18 is the last release of Python 2, and stays.
- `testfixtures` stays below 12, because `approvaltests` requires that.
