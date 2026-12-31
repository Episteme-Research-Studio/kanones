# Kanones

Reads dates as scholars write them (centuries, parts of centuries, split years, Olympiads,
periods) into inclusive year ranges, with a numbered rule and a stated reason for every
reading; flags what it cannot read, never guesses. Python package and CLI, R package,
OpenRefine service and agent skill, which must give the same answers. Owner: Episteme
Research Studio, s.r.o.

## Read first

- The rules in full: `RULES.md` (generated from `src/kanones/rules.py`)
- Architecture: `docs/ARCHITECTURE.md`; decisions: `docs/DECISIONS.md`; testing: `docs/TESTING.md`
- Contributing and releasing: `CONTRIBUTING.md`

## Commands

- Set up: `uv venv && uv pip install -e . --group dev`
- Lint, format, types: `ruff check . && ruff format --check . && mypy`
- Tests: `pytest --cov` (fails below 95% coverage)
- Generated files in step with their sources: `python tools/build.py` (write) or `--check`
- R: `R CMD INSTALL r/kanones`, then `python tests/crosscheck/crosscheck.py` (Python and R must agree)
- R package check: `R CMD build r/kanones && R CMD check --as-cran kanones_*.tar.gz`
- Real OpenRefine: `python tests/openrefine/run_openrefine.py --refine <unpacked OpenRefine>`

## Layout

- `src/kanones/` one module per stage: `years`, `settings`, `normalise`, `grammar`, `periods`,
  `read`, `weights`, `table`, `rules`, `service`, `cli`
- `r/kanones/R/` one file per stage, the same rules; roxygen documentation
- `skills/kanones/` the agent skill; `scripts/kanones/` and `references/RULES.md` are generated, never edited
- `tests/unit`, `tests/integration`, `tests/property`, `tests/crosscheck`, `tests/openrefine`;
  `tests/data/gold.csv` is written by `tests/data/make_gold.py`, which must never import kanones

## Conventions

- Python 3.11+, standard library only at run time; R 4.1+, `stringi` only.
- A change to a reading (a rule, a default, a phrase of a reason) is made in Python and R
  together, with tests in both, and the crosscheck must report no differences. Add it to
  `src/kanones/rules.py` (its examples are tests), record it in `docs/DECISIONS.md` and
  the changelog.
- Regular expressions run in ASCII mode in Python, as PCRE does in R.
- Never guess: a date that is not certain is `ambiguous` (with its readings) or `unreadable`
  (with its reason). Never rewrite the user's text.
- Errors in what the user gave (a setting, a column, a slice) raise `InputError` naming it.
- Tests first for new behaviour. Keep `ruff`, strict `mypy` and coverage clean.
