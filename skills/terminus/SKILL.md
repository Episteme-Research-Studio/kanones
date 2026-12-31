---
name: terminus
description: Read dates as scholars write them (c. 350 BC, 2nd half of the 4th c. BC, 366/5, Ol. 100.1, Hellenistic) into exact year ranges, each with the rule that produced it and a stated reason, and spread them over time slices as aoristic weights. Use when someone has a table, catalogue, corpus export or registry with a free-text date column and wants start and end years, EDTF, time slices or a check of their dates; or asks what a date expression means in years. Greek and Roman world; never guesses an era or a reading.
license: MIT (see LICENSE)
compatibility: Needs Python 3.11 or later and a shell. No network access and no other packages.
metadata:
  author: Denis Hakszer, Episteme Research Studio
  version: "0.1.0"
  homepage: https://epistemeresearchstudio.com/workshop/terminus.html
  source: https://github.com/Episteme-Research-Studio/terminus
---

# Terminus: dates as scholars write them, read into year ranges

Terminus reads each date by numbered rules (T01 to T16) and says which rules it used and
why. It never guesses: a date it cannot read with certainty is `ambiguous` (with its
possible readings) or `unreadable` (with the reason).

The package is bundled in this skill. Run it from the skill's folder as
`python3 scripts/tm.py <command> ...` (or as `terminus <command> ...` where the package is
installed with `pip install terminus-dates`). The rules, their defaults and examples are
in [references/RULES.md](references/RULES.md); read it when the person asks why a date
was read as it was.

## The rules you follow

1. **Never change the person's dates.** Terminus adds columns to a copy; the original
   column stays as written. If a date should be corrected, propose the correction and
   let the person make it.
2. **Never settle an ambiguity yourself.** For an `ambiguous` row, show the readings and
   ask. If a whole table is BC, say so and suggest `default_era = "BC"` in a
   `terminus.toml`; do not rewrite the dates.
3. **Report the conventions.** The numbers depend on settings scholars set differently
   ("c." = 25 years each way; "early" = the first third of a century). Say which
   settings were used, and change one only when the person has a reason, recorded in
   `terminus.toml`.
4. **Show the reason, not only the numbers.** Each row has a `reason` column; quote it
   when the person asks about a row.
5. **Periods are definitions, not facts.** The built-in period table holds conventional
   dates. If the analysis depends on period bounds, suggest a period table of their own
   (CSV: name, start, end, source), for example from PeriodO.

## Steps

1. **Find the date column.** Look at the table and its date column. Note dates without
   an era, and any expression you think no rule will read (try a few with
   `python3 scripts/tm.py parse "..."`).
2. **Read the column.**
   `python3 scripts/tm.py read FILE --column date --out dated.csv`
   It prints how many rows were read, ambiguous, unreadable and empty, and adds the
   columns `date_status`, `date_start`, `date_end`, `date_label`, `date_edtf`,
   `date_approximate`, `date_uncertain`, `date_rules`, `date_reason` and `date_readings`.
   Years are historical: -350 is 350 BC. If it stops with `terminus: ...`, the message
   names the column or setting at fault.
3. **Go through what was not read.** List the ambiguous and unreadable rows with their
   reasons, grouped by kind. Ask the person how each group should be read, and record
   their decisions (a settings file, a corrected copy they approve, or a period table).
4. **Time slices, if wanted.** Write the slices as a CSV (`label,start,end`, inclusive,
   historical years, no overlaps) and add `--slices slices.csv`: each row gets
   `date_w_<label>` and `date_w_outside`, summing to 1.
5. **Report.** Give the counts, the settings used, the rows still unread, and hand over
   the new CSV. Explain a rule with `python3 scripts/tm.py explain T07`.

## Example

```
$ python3 scripts/tm.py parse "2nd half of the 4th c. BC" "366/5" "4th c."
2nd half of the 4th c. BC  ->  350–301 BC  [T06 T08]
    350–301 BC: the second half of a century (T06, T08).
366/5  ->  366–365 BC  [T12 T15]
    366–365 BC: an Attic civic year, midsummer to midsummer (T12; split_year = attic); no era given, and only BC fits (T15).
4th c.  ->  ambiguous  [T15]
    Ambiguous (T15): no era given; it reads as 400–301 BC or AD 301–400. Add the era, or set default_era.
```

## Settings (in a terminus.toml beside the data)

```
circa_years = 25          # "c. 350 BC" is 375-325 BC
parts = "thirds"          # or "quarters": early, mid, late
signed_numbers = "historical"   # -350 is 350 BC; "astronomical": -349 is 350 BC
default_era = "BC"        # only if the whole table is BC; otherwise leave it out
split_year = "attic"      # or "none": 366/5 as one of two years, marked uncertain
open_inclusive = true     # "after 366 BC" can be 366 BC itself
periods = "periods.csv"   # replaces the built-in period table
```

Pass it with `--settings terminus.toml`.

## What Terminus does not do

It does not date objects or infer dates from style or context; it reads dates already
given. It works in years, not months or days, and reads English scholarly usage.
Roman consular years, regnal years and rulers' reigns are not read in this version: they
come back `unreadable`, and a period table can cover rulers in the meantime.
