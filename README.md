<div align="center">

<img src="docs/assets/kanones-mark.svg" alt="Kanones" width="96" height="96">

# Kanones

### Dates and measures as scholars write them, read into ranges

*"2nd half of the 4th c. BC", "366/5", "Ol. 100.1"; "3 Attic stades", "2 iugera", "a talent of silver": each read by a numbered rule, with a stated reason, and never guessed.*

[![CI](https://github.com/Episteme-Research-Studio/kanones/actions/workflows/ci.yml/badge.svg)](https://github.com/Episteme-Research-Studio/kanones/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/kanones?color=B08D3C)](https://pypi.org/project/kanones/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25851078.svg)](https://doi.org/10.5281/zenodo.25851078)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-1F2A44)](LICENSE)
[![python](https://img.shields.io/badge/python-%E2%89%A53.11-1F2A44)](pyproject.toml)
[![R](https://img.shields.io/badge/R-%E2%89%A54.1-1F2A44)](r/kanones/DESCRIPTION)
[![Agent Skills](https://img.shields.io/badge/agent%20skill-Claude%20%C2%B7%20Codex%20%C2%B7%20Copilot%20%C2%B7%20Gemini-B08D3C)](skills/kanones/SKILL.md)

[Dates](#dates) · [Measures](#measures) · [Python](#python) · [R](#r) · [OpenRefine](#openrefine) · [Agent skill](#agent-skill) · [Tested on](#what-it-has-been-tested-on) · [Rulebook](RULES.md)

</div>

---

Catalogues, corpora and registries of the ancient world record two kinds of quantity the
way scholars write them, not the way an analysis needs them: dates ("early 4th c. BC",
"366/5", "Hellenistic") and measures ("3 stades", "12 feet 3 palms", "40 drachms").
Before any count, map or model, someone turns these into numbers. Usually that is done by
hand, and the conventions are almost never written down: whether "early" is a third or a
quarter of a century, or whether a stade is Attic or Olympic.

*Kanones* (κανόνες, "rules", also "measuring rods") turns them into ranges by numbered
rules, and writes down the conventions. Every result gives its low and high value, the
rules it used and a reason a reader can check. Anything it cannot read with certainty is
flagged with its possible readings or its reason. It never changes the original text and
never guesses.

| Written | Read as | Rules | Reason (shortened) |
| --- | --- | --- | --- |
| 2nd half of the 4th c. BC | 350–301 BC | T06 T08 | the second half of a century |
| 366/5 | 366–365 BC | T12 T15 | an Attic civic year; no era given, and only BC fits |
| Ol. 100.1 | 380–379 BC | T13 | Olympiad 100, year 1 (Ol. 1.1 = 776/5 BC) |
| 4th c. | *ambiguous* | T15 | 400–301 BC or AD 301–400: add the era, or set default_era |
| 3 Attic stades | 529.2–532.8 m | M01 M03 M09 | 3 × stadion (600 feet each), Attic foot = 0.294–0.296 m |
| 2 iugera | 4979–5081 m² | M01 M08 M09 M10 | 2 × iugerum (28800 square feet each); only the Roman standard has the unit |
| c. 40 Attic drachms | 151.2–190.5 g | M01 M03 M06 M09 | 40 × drachm, 4.2–4.33 g; "c." widens it by 10% each way |
| 3 stades | *ambiguous* | M10 | Attic 529.2–532.8 m, Doric 585.0–590.4 m, Olympic 576.7–576.9 m, Samian 626.4–630.0 m |

It comes in four forms that give the same answers:

| Form | For | Start with |
| --- | --- | --- |
| Python package and command line | any pipeline; CSV in, CSV out | `pip install kanones` |
| R package | archaeologists and historians who work in R | `kn_read_column(df, dates = "date", measures = "length")` |
| OpenRefine service | cleaning a column where the catalogue is edited | `kanones serve` |
| Agent skill | researchers who work with Claude, ChatGPT/Codex, GitHub Copilot or Gemini | `skills/kanones/` |

It needs nothing but the standard library (Python 3.11+) or `stringi` (R 4.1+). It never
touches the network, except to answer OpenRefine on your own machine.

## Dates

Sixteen rules read years, decades, centuries and their parts, ranges and open ranges,
Attic split years, Olympiads and named periods. A read date becomes an inclusive range of
historical years (−350 is 350 BC; there is no year 0), with EDTF (the Library of Congress
standard, part of ISO 8601-2), and if you give time slices, aoristic weights over them.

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

The built-in period table holds conventional dates and says so in every reason. A project
whose argument depends on period bounds should supply its own, for example from PeriodO.

## Measures

Twelve rules read lengths, areas, volumes and weights: a quantity (whole, decimal,
fraction or number word) and a unit, compounds ("12 Roman feet 3 unciae") and ranges
("5–6 Olympic stades"). Each unit is an exact multiple of its standard's base unit (the
foot, the kotyle, the drachm or the libra). The base unit's modern value is a range taken
from a named source. So every result is a range in metres, square metres, litres or grams,
and the reason shows the arithmetic.

| Rule | Reads | Example |
| --- | --- | --- |
| M01 | A quantity and a unit | 3 stades, 12 feet |
| M02 | Fractions and number words | 1 1/2 talents, half a mina, three cubits |
| M03 | A named standard | 3 Attic stades, 2 Aeginetan staters |
| M04 | A compound quantity | 12 Roman feet 3 unciae |
| M05 | A range | 5–6 Olympic stades |
| M06 | Circa | c. 40 Attic drachms |
| M07 | Uncertain | 3 Attic stades? |
| M08 | Areas and volumes from the foot | 2 iugera, 3 sextarii |
| M09 | The standard's range | every reading, with its source |
| M10 | No standard named | 3 stades (ambiguous unless only one standard fits) |
| M11 | One word, two kinds of measure | 1 plethron (a length and an area) |
| M12 | Unreadable | anything else, with the reason |

The standards included are the Attic, Doric, Samian, Olympic and Roman feet; the Attic
kotyle and the Roman cubic foot; and the Attic, Aeginetan, Corinthian and Chian (Rhodian)
drachms and the Roman libra. Their modern values are in
[`standards.csv`](src/kanones/measures/standards.csv), each with its source. In this
version every one of them is marked *not yet verified* against the printed source. A
project that holds its own values (an Attic foot of 0.308 m, say) gives its own table
with the `standards` setting, and every reason then says the values were given by the user.

## Settings

The conventions on which scholars differ are settings, kept in a `kanones.toml` beside the
data and recorded with every result:

```toml
# dates
circa_years = 25                # "c. 350 BC" is 375-325 BC
parts = "thirds"                # or "quarters", for early, mid and late
signed_numbers = "historical"   # -350 is 350 BC; "astronomical": -349 is 350 BC
default_era = "BC"              # only if the whole table is BC
split_year = "attic"            # or "none"
open_inclusive = true           # "after 366 BC" can be 366 BC itself
periods = "periods.csv"         # your own period table (name, start, end, source)

# measures
circa_percent = 10              # "c. 40 drachms" is 10% wider each way
length_system = "attic"         # only if every unnamed length in the table is Attic
volume_system = "attic"
weight_system = "aeginetan"
standards = "standards.csv"     # your own values (system, dimension, low, high, source)
```

[RULES.md](RULES.md) gives each rule in full, with examples that are also tests.

## Python

```sh
pip install kanones
```

```python
from kanones import read, read_measure

d = read("2nd half of the 4th c. BC")
d.start, d.end, d.label, d.edtf  # (-350, -301, '350–301 BC', '-0349/-0300')

m = read_measure("3 Attic stades")
m.low, m.high, m.unit, m.label  # (529.2, 532.8, 'm', '529.2–532.8 m')
m.reason  # '529.2–532.8 m: 3 × stadion (600 feet each) on the Attic standard, foot = 0.294–0.296 m (M01, M03, M09).'
```

On the command line:

```sh
kanones date "c. 350 BC" "366/5"
kanones measure "3 Attic stades" "2 iugera"
kanones read corpus.csv --date date --measure length --out read.csv --slices slices.csv
kanones explain M10
```

`read` adds columns after the original ones, prefixed with the column's name. For a date
column: `_status`, `_start`, `_end`, `_label`, `_edtf`, `_approximate`, `_uncertain`,
`_rules`, `_reason` and `_readings`, and with `--slices` a weight per slice. For a
measure column: `_status`, `_low`, `_high`, `_unit`, `_label`, `_system`, `_dimension`,
`_approximate`, `_uncertain`, `_rules`, `_reason`, `_source` and `_readings`.

## R

```r
# install.packages("kanones", repos = "https://episteme-research-studio.r-universe.dev")
library(kanones)
kn_dates(c("c. 350 BC", "2nd half of the 4th c. BC", "4th c."))
kn_measures(c("3 Attic stades", "2 iugera", "3 stades"))
df <- kn_read_column(df, dates = "date", measures = "length",
                     slices = kn_slices(c("I", "II"), c(-480, -454), c(-455, -413)))
```

The date weights feed straight into aoristic packages such as datplot.

## OpenRefine

```sh
kanones serve          # http://127.0.0.1:8732
```

On the column: *Edit column → Add column by fetching URLs*, with the expression
`"http://127.0.0.1:8732/date?text=" + escape(value, "url")` for dates or
`"http://127.0.0.1:8732/measure?text=" + escape(value, "url")` for measures. Then use
*Add column based on this column* with `value.parseJson()["label"]` (or `low`, `high`,
`status`, `rules`, `reason`, ...). The fields are the same as the CSV columns.

## Agent skill

`skills/kanones/` is an [Agent Skill](https://agentskills.io) with the package bundled.
It tells the agent to read the columns, list what was not read with its reasons, and ask
the person how to settle each group. The agent never rewrites the data and never settles
an ambiguity or picks a standard itself. Install it in Claude, Codex, Copilot or Gemini
from this repository, or download `kanones.skill` from a release.

## What it has been tested on

| Test | Result |
| --- | --- |
| Gold sets: 226 dates and 151 measures, worked out by scripts that do not use Kanones | all read as expected, in Python and in R |
| Crosscheck: every column, reason included, on 3,226 dates under four settings and 3,151 measures under three | 0 differences between Python and R |
| A real OpenRefine 3.10, both gold sets through the service | 226 of 226 and 151 of 151 rows as expected |
| Property tests: parts tile their century, ranges never run backwards, weights sum to 1, measures scale with their quantity, any text gets a status | thousands of cases each |
| Python: ruff, strict mypy, 788 tests, coverage | 99% |
| R: lintr, testthat, `R CMD check --as-cran` | 0 lints, 98% coverage, no warnings |

What this does not establish is how much of a real catalogue Kanones reads. That needs a
published dataset with free-text values and expert numbers beside them; it is the next
benchmark.

## What it does not do

It does not date objects, and it does not infer dates or standards from style or context.
It reads only values already written. It works in years, reads English scholarly usage,
and does not yet read consular or regnal years or rulers' reigns. It does not yet read
Persian, Egyptian or Near Eastern measures, coin denominations as money, or measures
written in Greek or Latin script.

## Cite

If Kanones is useful in your work, please cite the version you used. Every version is
archived on Zenodo: [10.5281/zenodo.25851078](https://doi.org/10.5281/zenodo.25851078)
stands for all versions and resolves to the latest. The details are in
[CITATION.cff](CITATION.cff), and GitHub's *Cite this repository* gives them in APA and
BibTeX.

## Licence and authorship

MIT. Written by [Denis Hakszer](https://orcid.org/0000-0002-3354-7315) at
[Episteme Research Studio, s.r.o.](https://epistemeresearchstudio.com), which holds the
copyright.
