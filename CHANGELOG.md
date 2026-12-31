# Changelog

All notable changes. Format follows [Keep a Changelog](https://keepachangelog.com/); versions
follow [semantic versioning](https://semver.org/). Before 1.0 a minor version may change a
reading; each such change is listed here with the rules it touches.

## [0.1.0] - 2026-12-31

First release.

### Added
- Sixteen rules, T01 to T16: years, signed numbers, circa, uncertain, decades, centuries,
  early/middle/late, halves, quarters, ranges (with a second year written short), open
  ranges, Attic split years, Olympiads, named periods, dates without an era, and
  unreadable dates with their reasons. The rulebook is `RULES.md`, generated from
  `src/terminus/rules.py`; every example in it is a test.
- Settings for the conventions scholars set differently: `circa_years`, `parts`,
  `signed_numbers`, `default_era`, `split_year`, `open_inclusive`, `periods`, read from a
  flat `terminus.toml`.
- Statuses `read`, `ambiguous` (with every reading), `unreadable` (with the reason) and
  `empty`; labels in words and EDTF Level 1 (astronomical years, so 350 BC is -0349).
- Aoristic weights over time slices, every year equally likely, summing to 1.
- Python package with a command line (`terminus parse | read | rules | explain | serve`),
  standard library only; R package (`tm_read`, `tm_read_column`, `tm_weights`, ...), with
  `stringi` only; a local service for OpenRefine's "Add column by fetching URLs"; and an
  agent skill with the package bundled.
- A gold set of 226 expressions worked out independently of the code, read by both
  languages; a crosscheck that compares every column of Python and R on 3,226 dates under
  four settings; an end-to-end test through a real OpenRefine.

[0.1.0]: https://github.com/Episteme-Research-Studio/terminus/releases/tag/v0.1.0
