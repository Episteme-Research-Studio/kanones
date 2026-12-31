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

## ADR-008: The distribution is called kanones
The tool began as Terminus (dates only). `terminus` is taken on PyPI, and dates and
measures turned out to be the same problem: a written quantity read into a range by
stated conventions. One package, `kanones` on PyPI, in R and as the import name; the
earlier `kanon` belongs to an unrelated history-of-astronomy library. Revisit never.

## ADR-009: Years from 9999 BC to AD 9999
EDTF needs a different notation beyond four figures, and the R package works in doubles.
Kanones is for historical dates; anything beyond is unreadable with that reason.

## ADR-010: The service returns the CSV columns
OpenRefine works in cells: a JSON list of rules arrives as the text `["T01"]`. The service
returns the same flat fields as the CSV (rules as "T01 T03"), found in the real-OpenRefine
test. The Python API and `--json` keep lists.

## ADR-011: A built-in period table, labelled as conventional
A small table makes the tool useful at once; every reason that uses it says "the built-in
table of conventional dates". Projects whose argument depends on period bounds supply their
own (for example from PeriodO). Revisit if PeriodO can be bundled with stable identifiers.

## ADR-012: Dates and measures in one package
Both read a free-text column into a range by numbered rules with stated conventions, and
both need the same machinery: settings recorded with results, the four statuses, reasons,
the rulebook, CSV in and out, the service, the skill and the Python/R parity. Two packages
would duplicate it and drift. Rules are numbered T (dates) and M (measures); each part is
a subpackage. Revisit if a third kind of quantity arrives that shares less.

## ADR-013: A measure is a range, from the standard's modern range
The factor of a unit to its base is exact (a stade is 600 feet); the modern value of the
base is not. Each standard carries a low and a high value from a cited study, and every
result is low to high. A single "best" value would hide the disagreement the reader most
needs to see. Revisit never.

## ADR-014: No standard named is ambiguous
"3 stades" is 529–533 m on the Attic foot and 626–630 m on the Samian. Unless only one
standard has the unit (iugerum: Roman) or the project sets `length_system`,
`volume_system` or `weight_system`, the result is ambiguous with every reading. As
ADR-001, for measures.

## ADR-015: The standards and units are data, shared by both languages
They live in two CSV files in the Python package; the R package carries copies made by
`tools/build.py`. A value and its source sit together, a project can replace the values
without code, and Python and R cannot disagree about a number. Revisit if the tables grow
beyond what a CSV can review comfortably.

## ADR-016: Modern values are marked "not yet verified" until checked in print
The values were compiled from the cited studies but not checked against the printed
pages before this release. Every reading shows the source; the `status` column says
whether the value is verified. A value becomes verified only when someone has read the
page. Persian and Near Eastern standards are left out until there is a source good
enough to cite.

## ADR-017: Reasons name the base unit in the plural above one
"3 × stadion (600 feet each)", "1/4 foot each". Reasons are read by scholars and should
read as English; the change is in Python and R together, checked by the crosscheck.
