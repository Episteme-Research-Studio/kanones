# Contributing

Thank you for looking. Terminus is small on purpose: every rule can be read in a few lines
and explained in a sentence, and the Python and R versions must give the same answers.
Changes are welcome on those terms.

## Reporting a problem

Open an issue with the date expressions that are read wrongly (or not read), what you
expected, and the source of the convention you expected. A date form used in your field
that no rule reads is a welcome report.

## Changing a reading

A new rule, a changed default or a changed reason is a change to the rulebook. Please
open an issue first and say which publications or catalogues use the form. It must then
be made in both `src/terminus/` and `r/terminus/`, with tests in both, added to
`src/terminus/rules.py` with examples, and `tests/crosscheck/crosscheck.py` must still
report no differences.

## Before a pull request

```sh
uv venv && uv pip install -e . --group dev
ruff check . && ruff format --check . && mypy
pytest --cov
python tools/build.py                     # RULES.md, the skill's copy, R's gold set
R CMD INSTALL r/terminus && python tests/crosscheck/crosscheck.py
```

New behaviour comes with its test, written first. Record user-facing changes under
*Unreleased* in `CHANGELOG.md`.

## Releasing (maintainers)

1. Set the version in `src/terminus/__init__.py`, `r/terminus/DESCRIPTION`,
   `skills/terminus/SKILL.md` (metadata) and `CITATION.cff`, and date the section in
   `CHANGELOG.md`. `tests/integration/test_skill.py` checks that they agree.
2. Run `python tools/build.py`, commit, tag `vX.Y.Z`, push the tag. The release workflow
   checks the versions, publishes to PyPI and creates the GitHub release; Zenodo then
   mints the DOI. r-universe builds the R package from the repository.
