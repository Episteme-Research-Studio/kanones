# Changelog

All notable changes. Format follows [Keep a Changelog](https://keepachangelog.com/); versions
follow [semantic versioning](https://semver.org/). Before 1.0 a minor version may change a
reading; each such change is listed here with the rules it touches.

## [0.1.0] - 2026-12-31

First release: one package with two parts, dates and measures.

### Added
- Dates. Sixteen rules, T01 to T16: years, signed numbers, circa, uncertain, decades, centuries,
  early/middle/late, halves, quarters, ranges (with a second year written short), open
  ranges, Attic split years, Olympiads, named periods, dates without an era, and
  unreadable dates with their reasons. The rulebook is `RULES.md`, generated from
  `src/kanones/rules.py`; every example in it is a test.
- Settings for the conventions scholars set differently: `circa_years`, `parts`,
  `signed_numbers`, `default_era`, `split_year`, `open_inclusive`, `periods`, read from a
  flat `kanones.toml`.
- Statuses `read`, `ambiguous` (with every reading), `unreadable` (with the reason) and
  `empty`; labels in words and EDTF Level 1 (astronomical years, so 350 BC is -0349).
- Aoristic weights over time slices, every year equally likely, summing to 1.
- Measures. Twelve rules, M01 to M12: a quantity (whole, decimal, fraction or number word)
  and a unit, a named standard, compounds, ranges, circa, uncertain, areas and volumes
  from the foot, the standard's range, no standard named, one word for two kinds of
  measure, and unreadable measures with their reasons. Lengths, areas, volumes and
  weights become modern ranges (m, m², l, g), each reason showing the arithmetic and
  the standard's value.
- Two shared tables, read by Python and R: `standards.csv` (Attic, Doric, Samian, Olympic
  and Roman feet; Attic kotyle and Roman cubic foot; Attic, Aeginetan, Corinthian and
  Chian drachms and the Roman libra; each with its source, all marked *not yet
  verified*) and `units.csv` (79 units as exact factors of their base).
- Settings for measures: `circa_percent`, `length_system`, `volume_system`,
  `weight_system`, and `standards` for a project's own values.
- Python package with a command line (`kanones date | measure | read | rules | explain | serve`),
  standard library only; R package (`kn_dates`, `kn_measures`, `kn_read_column`, `kn_weights`, ...), with
  `stringi` only; a local service (`/date`, `/measure`) for OpenRefine's "Add column by fetching URLs"; and an
  agent skill with the package bundled.
- Gold sets of 226 dates and 151 measures worked out independently of the code, read by
  both languages; a crosscheck that compares every column of Python and R on 3,226 dates
  under four settings and 3,151 measures under three; an end-to-end test of both through
  a real OpenRefine.

[0.1.0]: https://github.com/Episteme-Research-Studio/kanones/releases/tag/v0.1.0
