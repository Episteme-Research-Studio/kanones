# Architecture

Kanones has two readers, one for dates and one for measures, built the same way and
sharing their settings, statuses, errors, rulebook and outputs. Each stage is one module
in Python and one file in R, with the same names and the same order of steps.

```
src/kanones/
  errors.py  settings.py  rules.py          shared: InputError, the settings, the rulebook
  dates/     years normalise grammar periods read weights
  measures/  units (+ standards.csv, units.csv) normalise read
  table.py  cli.py  service.py              CSV in and out, the command line, OpenRefine
```

## Dates

| Stage | Python | R | Does |
| --- | --- | --- | --- |
| 1 | `dates/normalise.py` | `dates-normalise.R` | One canonical string: lower case, NFKC, one spelling per word (`bc`, `circa`, `century 4`, `half 2`, `after`, `olympiad 100.1`), ranges joined by ` - ` |
| 2 | `dates/grammar.py` | `dates-grammar.R` | One function per kind of end (year, decade, split year, century, Olympiad, period) turns a piece into an *atom*: its rules, its phrase, and a function from an era to its years |
| 3 | `dates/read.py` | `dates-read.R` | The expression: one atom, a range of two (every cut at ` - ` is tried) or an open range; the era settled (written, carried across a range, the default, or the only one that fits); the status and the reason |
| 4 | `dates/weights.py` | `dates-weights.R` | Time slices checked; each read date spread over them |

`years` is the only place where historical and astronomical years meet.

### Why atoms carry a function of the era

The era is often settled only after the whole expression is read: "4th–3rd c. BC" gives
its era once, at the end; "366/5" has none but can only be BC; "4th c." has none and
could be either. An atom therefore does not compute its years when it is read: the reader
tries the era it has, or each era in turn, and keeps what is valid. One mechanism covers
written eras, defaults, inference and ambiguity.

## Measures

| Stage | Python | R | Does |
| --- | --- | --- | --- |
| 1 | `measures/units.py` | `measures-units.R` | The two tables: `standards.csv` (each base unit's modern low and high value, with its source) and `units.csv` (each unit as an exact factor of its base: foot, foot², foot³, kotyle, drachm or libra) |
| 2 | `measures/normalise.py` | `measures-normalise.R` | One canonical string: fractions and number words to numbers, "c." and "?", "of silver" and other filler words removed, ranges joined by ` - ` |
| 3 | `measures/read.py` | `measures-read.R` | Terms (a quantity and a unit), compounds and ranges; the standard settled (named, the only one with all the units, or the setting); the total, the status and the reason |

### Why every value is a range

A unit is an exact multiple of its base (a stade is 600 feet), but the modern value of
the base is not exact: studies of buildings and weights give a span. The reader carries
the low and the high value through the arithmetic, in the same order in both languages
(`total += quantity × factor`, then `total × base³ × scale`), so the reason can show the
sum and Python and R agree to the last digit.

### Why the tables are data

The standards and units are CSV files that both languages read, so a value lives in one
place and its source sits beside it. A project replaces the standards' values with its
own (`standards`) without touching code, and every reason then says so.

## Statuses, never exceptions

A value that cannot be read is a result (`unreadable`, with its reason), not an error;
`Invalid` is caught inside each reader. `InputError` is only for what the caller must
fix: a setting, a column, a slice, a period table, a standards table, each named.

## Generated files

`tools/build.py` writes `RULES.md` (both rule sets), the skill's copy of the package
(modules and tables) and of the rulebook, and the R package's copies of the gold sets and
the two tables; `--check` (run in CI) fails if any has drifted.
