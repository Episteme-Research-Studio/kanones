# Kanones

Reads dates and measures as scholars write them into ranges: dates (centuries and their
parts, split years, Olympiads, periods) into inclusive year ranges, measures (lengths,
areas, volumes, weights on named standards) into modern ranges. Every reading gets a
numbered rule and a stated reason; it flags what it cannot read and never guesses.
Python package and CLI, R package, OpenRefine service and agent skill, which must give
the same answers. Owner: Episteme Research Studio, s.r.o.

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

- `src/kanones/` shared: `errors`, `settings`, `rules`, `table`, `service`, `cli`
- `src/kanones/dates/` one module per stage: `years`, `normalise`, `grammar`, `periods`, `read`, `weights`
- `src/kanones/measures/` `units` (with `standards.csv` and `units.csv`, shared with R), `normalise`, `read`
- `r/kanones/R/` one file per stage, the same rules; roxygen documentation
- `skills/kanones/` the agent skill; `scripts/kanones/` and `references/RULES.md` are generated, never edited
- `tests/unit`, `tests/integration`, `tests/property`, `tests/crosscheck`, `tests/openrefine`;
  `tests/data/gold.csv` and `gold_measures.csv` are written by `make_gold.py` and
  `make_gold_measures.py`, which must never import kanones

## Conventions

- Python 3.11+, standard library only at run time; R 4.1+, `stringi` only.
- A change to a reading (a rule, a default, a phrase of a reason) is made in Python and R
  together, with tests in both, and the crosscheck must report no differences. Add it to
  `src/kanones/rules.py` (its examples are tests), record it in `docs/DECISIONS.md` and
  the changelog.
- Regular expressions run in ASCII mode in Python, as PCRE does in R.
- Never guess: a value that is not certain is `ambiguous` (with its readings) or `unreadable`
  (with its reason). A measure with no standard named is ambiguous unless only one fits or a
  setting chooses one. Never rewrite the user's text.
- A modern value of a standard comes from a cited source, in `standards.csv`, never from code.
- Errors in what the user gave (a setting, a column, a slice, a standards table) raise `InputError` naming it.
- Tests first for new behaviour. Keep `ruff`, strict `mypy` and coverage clean.
