# Testing

| Layer | Where | What it establishes |
| --- | --- | --- |
| Unit | `tests/unit/` | Each module on its own: year arithmetic, every rule with its limits and impossibilities, statuses, reasons word for word, settings, period tables and slices with named errors |
| Rulebook | `tests/unit/test_rules.py` | Every example in `RULES.md` reads as written; every rule id in the code is in the rulebook |
| Property | `tests/property/` | Over thousands of generated inputs: parts, halves and quarters tile their century in both eras; adding years never lands on year 0; any text gets a status and never raises; weights sum to 1 |
| Gold set | `tests/data/gold.csv` | 226 expressions with expected readings worked out by `make_gold.py`, which does not use the package; read by both languages |
| Integration | `tests/integration/` | The command line, the service over real HTTP, the skill as an agent runs it, the generated files |
| Crosscheck | `tests/crosscheck/crosscheck.py` | Python and R agree on every column, the reason included, on the gold set and 3,000 generated dates under four settings |
| OpenRefine | `tests/openrefine/run_openrefine.py` | A real OpenRefine reads the gold set's dates through the service as the gold set says |
| R | `r/terminus/tests/testthat/` and `R CMD check --as-cran` | The R package on its own, documented, on Linux, macOS and Windows |

CI runs all of it on every push. Property tests use a fixed seed in CI
(`HYPOTHESIS_PROFILE=ci`). Coverage below 95% fails the build.
