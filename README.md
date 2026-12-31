<div align="center">

<img src="docs/assets/terminus-mark.svg" alt="Terminus" width="96" height="96">

# Terminus

### Dates as scholars write them, read into year ranges

*"c. 350 BC", "2nd half of the 4th c. BC", "366/5", "Ol. 100.1", "Hellenistic": each read by a numbered rule, with a stated reason, and never guessed.*

[![CI](https://github.com/Episteme-Research-Studio/terminus/actions/workflows/ci.yml/badge.svg)](https://github.com/Episteme-Research-Studio/terminus/actions/workflows/ci.yml)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-1F2A44)](LICENSE)
[![python](https://img.shields.io/badge/python-%E2%89%A53.11-1F2A44)](pyproject.toml)
[![R](https://img.shields.io/badge/R-%E2%89%A54.1-1F2A44)](r/terminus/DESCRIPTION)
[![Agent Skills](https://img.shields.io/badge/agent%20skill-Claude%20%C2%B7%20Codex%20%C2%B7%20Copilot%20%C2%B7%20Gemini-B08D3C)](skills/terminus/SKILL.md)

[The rules](#the-rules) · [Python](#python) · [R](#r) · [OpenRefine](#openrefine) · [Agent skill](#agent-skill) · [What it has been tested on](#what-it-has-been-tested-on) · [Rulebook](RULES.md)

</div>

---

Catalogues, corpora and registries date things the way scholars write: by century and
part of a century, by archon year, by Olympiad, by period, with "c." and "?". Before any
analysis someone turns these into numbers, usually by hand, and almost never records the
conventions used. Two errors pass unnoticed: 350 BC counted as year −350 in a standard that
needs −349 (there is no year 0), and "early" meaning a third of a century in one row and a
quarter in the next.

Terminus reads each date by one of sixteen numbered rules and returns its first and last
year, the rules it used, and a reason a reader can check:

| Written | Read as | Rules | Reason |
| --- | --- | --- | --- |
| c. 350 BC | 375–325 BC | T01 T03 | a year with "c.", 25 years each way (circa_years = 25) |
| 2nd half of the 4th c. BC | 350–301 BC | T06 T08 | the second half of a century |
| 366/5 | 366–365 BC | T12 T15 | an Attic civic year; no era given, and only BC fits |
| Ol. 100.1 | 380–379 BC | T13 | Olympiad 100, year 1 (Ol. 1.1 = 776/5 BC) |
| late 5th–early 4th c. BC | 433–367 BC | T06 T07 T10 | a range from the late third of a century to the early third of the next |
| 4th c. | *ambiguous* | T15 | it reads as 400–301 BC or AD 301–400: add the era, or set default_era |
| 366/7 BC | *unreadable* | T16 | not a split year: the second year must be the year after the first |

It never changes the original text, and it never guesses: a date it cannot read with
certainty is flagged with its possible readings or its reason. It writes EDTF (the
Library of Congress standard, part of ISO 8601-2), and spreads read dates over a study's
time slices as aoristic weights.

It comes in four forms that give the same answers:

| Form | For | Start with |
| --- | --- | --- |
| Python package and command line | any pipeline; CSV in, CSV out | `pip install terminus-dates` |
| R package | archaeologists and historians who work in R | `tm_read_column(df, "date")` |
| OpenRefine service | cleaning a date column where the catalogue is edited | `terminus serve` |
| Agent skill | researchers who work with Claude, ChatGPT/Codex, GitHub Copilot or Gemini | `skills/terminus/` |

It needs nothing but the standard library (Python 3.11+) or `stringi` (R 4.1+), and it
never touches the network except to answer OpenRefine on your own machine.

## The rules

| Rule | Reads | Example |
| --- | --- | --- |
| T01 | A year | 350 BC, AD 14, 14 CE |
| T02 | A signed number | −350 |
| T03 | Circa | c. 350 BC |
| T04 | Uncertain | 350 BC? |
| T05 | A decade | 350s BC |
| T06 | A century | 4th c. BC, fourth century AD |
| T07 | Early, middle or late | early 4th c. BC |
| T08 | A half | first half of the 4th c. BC |
| T09 | A quarter | 3rd quarter of the 4th c. BC |
| T10 | A range | 400–350 BC, 450–25 BC, 27 BC–AD 14 |
| T11 | An open range | after 366 BC, t.a.q. 323 BC |
| T12 | A split year | 366/5 BC |
| T13 | An Olympiad | Ol. 100.1 |
| T14 | A named period | Classical, Hellenistic period |
| T15 | No era | 4th c. (ambiguous unless only one era fits) |
| T16 | Unreadable | anything else, with the reason |

[RULES.md](RULES.md) gives each rule in full, with examples that are also tests. Seven
conventions on which scholars differ are settings, kept in a `terminus.toml` beside the
data and recorded with every result:

```toml
circa_years = 25            # "c. 350 BC" is 375-325 BC
parts = "thirds"            # or "quarters", for early, mid and late
signed_numbers = "historical"   # -350 is 350 BC; "astronomical": -349 is 350 BC
default_era = "BC"          # only if the whole table is BC
split_year = "attic"        # or "none"
open_inclusive = true       # "after 366 BC" can be 366 BC itself
periods = "periods.csv"     # your own period table (name, start, end, source), e.g. from PeriodO
```

The built-in period table holds conventional dates and says so in every reason. A project
whose argument depends on period bounds should supply its own.

## Python

```sh
pip install terminus-dates
```

```python
from terminus import read

d = read("2nd half of the 4th c. BC")
d.start, d.end, d.label, d.edtf  # (-350, -301, '350–301 BC', '-0349/-0300')
d.rules, d.reason  # (('T06', 'T08'), '350–301 BC: the second half of a century (T06, T08).')
```

On the command line:

```sh
terminus parse "c. 350 BC" "366/5"
terminus read corpus.csv --column date --out dated.csv --slices slices.csv
terminus explain T07
```

`read` adds `date_status`, `date_start`, `date_end`, `date_label`, `date_edtf`,
`date_approximate`, `date_uncertain`, `date_rules`, `date_reason` and `date_readings`
after the original columns, and with `--slices` a weight per slice (`date_w_<label>`,
`date_w_outside`). Years are historical: −350 is 350 BC.

## R

```r
# install.packages("terminus", repos = "https://episteme-research-studio.r-universe.dev")
library(terminus)
tm_read(c("c. 350 BC", "2nd half of the 4th c. BC", "4th c."))
df <- tm_read_column(df, "date", slices = tm_slices(c("I", "II"), c(-480, -454), c(-455, -413)))
```

The weights feed straight into aoristic packages such as datplot.

## OpenRefine

```sh
terminus serve          # http://127.0.0.1:8732
```

On the date column: *Edit column → Add column by fetching URLs*, with the expression
`"http://127.0.0.1:8732/read?text=" + escape(value, "url")`. Then *Add column based on
this column* with `value.parseJson()["label"]` (or `start`, `end`, `status`, `rules`,
`reason`). The fields are the same as the CSV columns.

## Agent skill

`skills/terminus/` is an [Agent Skill](https://agentskills.io) with the package bundled.
It tells the agent to read the column, list what was not read with its reasons, ask the
person how to settle each group, and never rewrite the dates or settle an ambiguity
itself. Install it in Claude, Codex, Copilot or Gemini from this repository, or download
`terminus.skill` from a release.

## What it has been tested on

| Test | Result |
| --- | --- |
| Gold set: 226 expressions, worked out by a script that does not use Terminus | all read as expected, in Python and in R |
| Crosscheck: every column, reason included, on 3,226 dates under four settings | 0 differences between Python and R |
| A real OpenRefine 3.10, the gold set through the service | 226 of 226 rows as expected |
| Property tests: parts tile their century, ranges never run backwards, weights sum to 1, any text gets a status | thousands of cases each |
| Python: ruff, strict mypy, 538 tests, coverage | 99% |
| R: lintr, testthat, `R CMD check --as-cran` | 0 lints, 99% coverage, no warnings |

What this does not establish: how much of a real catalogue Terminus reads. That needs a
published dataset with free-text dates and expert numeric dates beside them; it is the
next benchmark.

## What it does not do

It does not date objects or infer dates from style or context. It works in years, reads
English scholarly usage, and does not yet read consular or regnal years or rulers'
reigns (planned for 0.2 and 0.3; a period table can cover rulers meanwhile).

## Cite

If Terminus is useful in your work, please cite the version you used; GitHub's *Cite this
repository* gives APA and BibTeX from [CITATION.cff](CITATION.cff).

## Licence and authorship

MIT. Written by [Denis Hakszer](https://orcid.org/0000-0002-3354-7315) at
[Episteme Research Studio, s.r.o.](https://epistemeresearchstudio.com), which holds the
copyright.
