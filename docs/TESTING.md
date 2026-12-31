# Testing

| Layer | Where | What it establishes |
| --- | --- | --- |
| Unit | `tests/unit/` | Each module on its own: year arithmetic, every rule with its limits and impossibilities, statuses, reasons word for word, settings, period tables, standards tables and slices with named errors |
| Rulebook | `tests/unit/test_rules.py` | Every example in `RULES.md` (dates and measures) reads as written; every rule id in the code is in the rulebook |
| Property | `tests/property/` | Over thousands of generated inputs: parts, halves and quarters tile their century in both eras; adding years never lands on year 0; weights sum to 1; a measure scales with its quantity, and its low is positive and never above its high; any text gets a status and never raises |
| Gold sets | `tests/data/gold.csv`, `tests/data/gold_measures.csv` | 226 dates and 151 measures with expected readings worked out by `make_gold.py` and `make_gold_measures.py`, which do not use the package; read by both languages |
| Integration | `tests/integration/` | The command line, the service over real HTTP, the skill as an agent runs it, the generated files |
| Crosscheck | `tests/crosscheck/crosscheck.py` | Python and R agree on every column, the reason included: the dates gold set and 3,000 generated dates under four settings, and the measures gold set and 3,000 generated measures under three |
| OpenRefine | `tests/openrefine/run_openrefine.py` | A real OpenRefine reads both gold sets through `/date` and `/measure` as the gold sets say |
| R | `r/kanones/tests/testthat/` and `R CMD check --as-cran` | The R package on its own, documented, on Linux, macOS and Windows |

CI runs all of it on every push. Property tests use a fixed seed in CI
(`HYPOTHESIS_PROFILE=ci`; `deep` runs 2,000 cases each). Coverage below 95% fails the
build.

The gold sets check arithmetic, not scholarship: they compute what the rules say from the
values in `standards.csv`. Whether those values are right is a question for the printed
sources each row cites.
