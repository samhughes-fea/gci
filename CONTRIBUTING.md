# Contributing

The rules are in [AGENTS.md](AGENTS.md) and the shared standard in
[development guidelines](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards): work through a
pull request with a Conventional Commit title, one concern per pull request, and a
`CHANGELOG.md` line under `## [Unreleased]` ending with the PR number.

## Checks

CI runs the same checks (`tests.yml`, the suite's shared test workflow):

```bash
pip install -e ".[dev]"
pip install -r requirements/lint.txt
ruff check .                    # lint (pinned ruff)
mypy                            # typecheck (pinned mypy; level in pyproject.toml)
pytest -q                       # the test suite
python examples/run_all.py      # every example runs
python -m build                 # sdist and wheel
python -m twine check --strict dist/*
```
