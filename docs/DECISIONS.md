# Decision log

Decisions that shape the readings and the code. Format: decision, reasons, revisit trigger.
Numbering is kept stable.

## ADR-001: Never guess
A date without an era is ambiguous unless only one era fits or the user sets one; an
expression no rule reads is unreadable, with its reason. A wrong date that looks right is
worse than a gap: it moves silently into every later count. Never revisit.

## ADR-002: Numbered rules with written conventions
Scholars differ on what "c." and "early" mean; the disagreement is legitimate, the silence
about it is not. Each convention is a setting with a stated default, and every reading names
its rules and settings. Revisit a default when a field's usage is documented otherwise.

## ADR-003: Historical years inside, astronomical years only in EDTF
Most archaeological datasets write -350 for 350 BC with no year 0; EDTF counts a year 0.
All conversion passes through `years.to_astronomical` / `from_astronomical`. Never revisit.

## ADR-004: Inclusive ranges, parts in time order
A range includes both its years. Parts of a century count from its first year in time
order (for 4th c. BC from 400 BC), so early, middle and late tile the century in both eras:
thirds of 34, 33 and 33 years. Tested as a property.

## ADR-005: Python and R give identical results, reasons included
Many archaeologists work in R. The crosscheck compares every column on the gold set and
3,000 generated dates under four settings. Python's regular expressions run in ASCII mode,
as PCRE does in R, so that the two read the same characters as digits and spaces.

## ADR-006: Standard library only in Python; only `stringi` in R
The tool must install anywhere, including a bundled agent skill and air-gapped archives.

## ADR-007: Python 3.11 and later
`tomllib` is in the standard library from 3.11; 3.10 reached end of life in October 2026.

## ADR-008: The distribution is called terminus-dates
`terminus` on PyPI belongs to an unrelated package. The import name stays `terminus`, and
the R package is `terminus`.

## ADR-009: Years from 9999 BC to AD 9999
EDTF needs a different notation beyond four figures, and the R package works in doubles.
Terminus is for historical dates; anything beyond is unreadable with that reason.

## ADR-010: The service returns the CSV columns
OpenRefine works in cells: a JSON list of rules arrives as the text `["T01"]`. The service
returns the same flat fields as the CSV (rules as "T01 T03"), found in the real-OpenRefine
test. The Python API and `--json` keep lists.

## ADR-011: A built-in period table, labelled as conventional
A small table makes the tool useful at once; every reason that uses it says "the built-in
table of conventional dates". Projects whose argument depends on period bounds supply their
own (for example from PeriodO). Revisit if PeriodO can be bundled with stable identifiers.
