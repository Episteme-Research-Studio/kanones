# Architecture

A date expression passes through five stages; each is one module in Python and one file
in R, with the same names and the same order of steps.

| Stage | Python | R | Does |
| --- | --- | --- | --- |
| 1 | `normalise.py` | `normalise.R` | One canonical string: lower case, NFKC, one spelling per word (`bc`, `circa`, `century 4`, `half 2`, `after`, `olympiad 100.1`), ranges joined by ` - ` |
| 2 | `grammar.py` | `grammar.R` | One function per kind of end (year, decade, split year, century, Olympiad, period) turns a piece into an *atom*: its rules, its phrase, and a function from an era to its years |
| 3 | `read.py` | `read.R` | The expression: one atom, a range of two (every cut at ` - ` is tried) or an open range; the era settled (written, carried across a range, the default, or the only one that fits); the status and the reason |
| 4 | `weights.py` | `weights.R` | Time slices checked; each read date spread over them |
| 5 | `table.py`, `cli.py`, `service.py` | `tm_read_column()` | CSV in and out, the command line, the OpenRefine service |

Around them: `years` (the only place where historical and astronomical years meet),
`settings` (the seven conventions), `periods` (the period tables), `rules` (the rulebook,
source of `RULES.md`, `terminus explain` and a test for every example), `errors`.

## Why atoms carry a function of the era

The era is often settled only after the whole expression is read: "4th–3rd c. BC" gives
its era once, at the end; "366/5" has none but can only be BC; "4th c." has none and
could be either. An atom therefore does not compute its years when it is read: the reader
tries the era it has, or each era in turn, and keeps what is valid. One mechanism covers
written eras, defaults, inference and ambiguity.

## Statuses, never exceptions

A date that cannot be read is a result (`unreadable`, with its reason), not an error;
`Invalid` is caught inside the reader. `InputError` is only for what the caller must fix:
a setting, a column, a slice, a period table, each named.

## Generated files

`tools/build.py` writes `RULES.md`, the skill's copy of the package and of the rulebook,
and the R package's copy of the gold set; `--check` (run in CI) fails if any has drifted.
