---
name: kanones
description: Read dates and measures as scholars write them into ranges, each with the rule that produced it and a stated reason. Dates (c. 350 BC, 2nd half of the 4th c. BC, 366/5, Ol. 100.1, Hellenistic) become year ranges, EDTF and aoristic weights; measures (3 Attic stades, 12 Roman feet 3 unciae, 2 iugera, a talent of silver) become modern ranges in m, m², l or g on a named standard. Use when someone has a table, catalogue, corpus export or registry with a free-text date or measure column, or asks what such an expression means in years or modern units. Greek and Roman world; never guesses an era, a standard or a reading.
license: MIT (see LICENSE)
compatibility: Needs Python 3.11 or later and a shell. No network access and no other packages.
metadata:
  author: Denis Hakszer, Episteme Research Studio
  version: "0.1.0"
  homepage: https://epistemeresearchstudio.com/workshop/kanones.html
  source: https://github.com/Episteme-Research-Studio/kanones
---

# Kanones: dates and measures as scholars write them, read into ranges

Kanones reads each date by numbered rules (T01 to T16) and each measure by numbered rules
(M01 to M12), and says which rules it used and why. It never guesses: a value it cannot
read with certainty is `ambiguous` (with its possible readings) or `unreadable` (with the
reason).

The package is bundled in this skill. Run it from the skill's folder as
`python3 scripts/kn.py <command> ...` (or as `kanones <command> ...` where the package is
installed with `pip install kanones`). The rules, their defaults and examples are in
[references/RULES.md](references/RULES.md); read it when the person asks why a value was
read as it was.

## The rules you follow

1. **Never change the person's data.** Kanones adds columns to a copy; the original
   columns stay as written. If a value should be corrected, propose the correction and
   let the person make it.
2. **Never settle an ambiguity yourself.** For an `ambiguous` row, show the readings and
   ask. If a whole table is BC, or every unnamed length is Attic, say so and suggest the
   setting (`default_era = "BC"`, `length_system = "attic"`) in a `kanones.toml`; do not
   rewrite the data, and do not pick a standard because it is the commonest.
3. **Report the conventions.** The numbers depend on settings scholars set differently
   ("c." = 25 years each way for dates and 10% for measures; "early" = the first third of
   a century). Say which settings were used, and change one only when the person has a
   reason, recorded in `kanones.toml`.
4. **Show the reason, not only the numbers.** Each row has a `reason` column; quote it
   when the person asks about a row. A measure's reason shows the arithmetic and the
   standard's value.
5. **Periods and standards are definitions, not facts.** The built-in period table holds
   conventional dates. The standards' modern values each cite a source and are marked
   *not yet verified* in this version: say so when a result matters to an argument, and
   suggest the person's own table (`periods`, `standards`) if they hold other values.

## Steps

1. **Find the columns.** Look at the table: which columns are dates, which are measures.
   Note dates without an era, measures without a standard, and any expression you think
   no rule will read (try a few with `python3 scripts/kn.py date "..."` or
   `python3 scripts/kn.py measure "..."`).
2. **Read them.**
   `python3 scripts/kn.py read FILE --date date --measure length --out read.csv`
   (repeat `--date` or `--measure` for more columns; give only the kinds the table has).
   It prints how many rows of each column were read, ambiguous, unreadable and empty.
   For a date column it adds `<column>_status`, `_start`, `_end`, `_label`, `_edtf`,
   `_approximate`, `_uncertain`, `_rules`, `_reason` and `_readings`; years are
   historical, so -350 is 350 BC. For a measure column it adds `<column>_status`, `_low`,
   `_high`, `_unit`, `_label`, `_system`, `_dimension`, `_approximate`, `_uncertain`,
   `_rules`, `_reason`, `_source` and `_readings`. If it stops with `kanones: ...`, the
   message names the column or setting at fault.
3. **Go through what was not read.** List the ambiguous and unreadable rows with their
   reasons, grouped by kind. Ask the person how each group should be read, and record
   their decisions (a settings file, a corrected copy they approve, a period or
   standards table).
4. **Time slices, if wanted.** Write the slices as a CSV (`label,start,end`, inclusive,
   historical years, no overlaps) and add `--slices slices.csv`: each date row gets
   `<column>_w_<label>` and `<column>_w_outside`, summing to 1.
5. **Report.** Give the counts, the settings used, the rows still unread, and hand over
   the new CSV. Explain a rule with `python3 scripts/kn.py explain T07` or `explain M10`.

## Example

```
$ python3 scripts/kn.py date "2nd half of the 4th c. BC" "4th c."
2nd half of the 4th c. BC  ->  350–301 BC  [T06 T08]
    350–301 BC: the second half of a century (T06, T08).
4th c.  ->  ambiguous  [T15]
    Ambiguous (T15): no era given; it reads as 400–301 BC or AD 301–400. Add the era, or set default_era.

$ python3 scripts/kn.py measure "3 Attic stades" "3 stades"
3 Attic stades  ->  529.2–532.8 m  [M01 M03 M09]
    529.2–532.8 m: 3 × stadion (600 feet each) on the Attic standard, foot = 0.294–0.296 m (M01, M03, M09).
3 stades  ->  ambiguous  [M10]
    Ambiguous (M10): no standard named, and it reads as Attic: 529.2–532.8 m | Doric: 585.0–590.4 m | Olympic: 576.7–576.9 m | Samian: 626.4–630.0 m; name the standard, or set length_system.
```

## Settings (in a kanones.toml beside the data)

```
circa_years = 25          # dates: "c. 350 BC" is 375-325 BC
parts = "thirds"          # or "quarters": early, mid, late
signed_numbers = "historical"   # -350 is 350 BC; "astronomical": -349 is 350 BC
default_era = "BC"        # only if the whole table is BC; otherwise leave it out
split_year = "attic"      # or "none": 366/5 as one of two years, marked uncertain
open_inclusive = true     # "after 366 BC" can be 366 BC itself
periods = "periods.csv"   # replaces the built-in period table
circa_percent = 10        # measures: "c. 40 drachms" is 10% wider each way
length_system = "attic"   # only if every unnamed length is Attic; also volume_system, weight_system
standards = "standards.csv"   # the project's own values (system, dimension, low, high, source)
```

Pass it with `--settings kanones.toml`.

## What Kanones does not do

It does not date objects, and it does not infer dates or standards from style or context.
It reads only values already written. It works in years, not months or days, and reads
English scholarly usage. Roman consular years, regnal years and rulers' reigns are not
read in this version, nor are Persian, Egyptian or Near Eastern measures, coin
denominations as money, or measures in Greek or Latin script: they come back
`unreadable`.
