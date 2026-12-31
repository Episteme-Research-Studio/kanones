"""The rulebook: every rule, what it reads, the settings that change it, and examples.

This registry is the single source of ``RULES.md`` (``python tools/build_docs.py``) and of
``terminus explain``. Every example is a test: the reading of its text must give the
label (or status) written beside it.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    """One rule of the rulebook."""

    id: str
    title: str
    reads: str
    settings: tuple[str, ...]
    examples: tuple[tuple[str, str], ...]


RULES: tuple[Rule, ...] = (
    Rule(
        "T01",
        "A year",
        "A whole year with its era, before or after the number: 350 BC, BCE, B.C.; AD, CE.",
        (),
        (("350 BC", "350 BC"), ("AD 14", "AD 14"), ("14 CE", "AD 14")),
    ),
    Rule(
        "T02",
        "A signed number",
        "A year written with a minus sign and no era, as in many datasets. Historical numbering "
        "has no year 0 (-350 is 350 BC); astronomical numbering has one (-349 is 350 BC).",
        ("signed_numbers",),
        (("-350", "350 BC"), ("−350", "350 BC")),
    ),
    Rule(
        "T03",
        "Circa",
        'A year with "c.", "ca.", "circa", "about" or "approximately" is widened by circa_years on '
        'each side. On anything wider than a year, "c." only marks the reading approximate.',
        ("circa_years",),
        (("c. 350 BC", "375–325 BC"), ("ca. AD 14", "12 BC–AD 39"), ("c. 4th c. BC", "400–301 BC")),
    ),
    Rule(
        "T04",
        "Uncertain",
        'A "?" anywhere marks the reading uncertain; the years do not change.',
        (),
        (("350 BC?", "350 BC"),),
    ),
    Rule(
        "T05",
        "A decade",
        "A decade written with s. In BC, the 350s run from 359 to 350 BC; in AD, from 350 to 359. "
        "The 0s AD are AD 1–9, the 0s BC 9–1 BC.",
        (),
        (("350s BC", "359–350 BC"), ("AD 350s", "AD 350–359")),
    ),
    Rule(
        "T06",
        "A century",
        "An ordinal century, in figures or words, with c., cent. or century. The 4th century BC "
        "is 400–301 BC; the 4th century AD is AD 301–400.",
        (),
        (("4th c. BC", "400–301 BC"), ("fourth century AD", "AD 301–400")),
    ),
    Rule(
        "T07",
        "Early, middle or late",
        "Early, mid- or middle, and late parts of a century. In thirds (the default) the parts are "
        "34, 33 and 33 years, in time order; in quarters, early and late are the first and last "
        "25 years and middle is the 50 between.",
        ("parts",),
        (
            ("early 4th c. BC", "400–367 BC"),
            ("mid-4th c. BC", "366–334 BC"),
            ("late 4th c. BC", "333–301 BC"),
        ),
    ),
    Rule(
        "T08",
        "A half",
        "The first or second half of a century, 50 years each.",
        (),
        (("first half of the 4th c. BC", "400–351 BC"), ("2nd half of the 4th c. BC", "350–301 BC")),
    ),
    Rule(
        "T09",
        "A quarter",
        "The first to fourth (or last) quarter of a century, 25 years each.",
        (),
        (("3rd quarter of the 4th c. BC", "350–326 BC"), ("last quarter of the 4th c. BC", "325–301 BC")),
    ),
    Rule(
        "T10",
        "A range",
        'Two of the above joined by a dash or "to", from the start of the first to the end of the '
        "second. An era written once applies to both ends; a second year written short takes "
        "the first's leading figures (450–25 BC is 450–425 BC).",
        (),
        (
            ("400–350 BC", "400–350 BC"),
            ("late 5th–early 4th c. BC", "433–367 BC"),
            ("27 BC–AD 14", "27 BC–AD 14"),
            ("450–25 BC", "450–425 BC"),
        ),
    ),
    Rule(
        "T11",
        "An open range",
        "After, post, not before, later than, terminus post quem (t.p.q.) give a start and no end; "
        "before, ante, not after, earlier than, terminus ante quem (t.a.q.) give an end and no "
        "start. Inclusive by default: after 366 BC can be 366 BC itself; after a longer span "
        "starts at its last year.",
        ("open_inclusive",),
        (("after 366 BC", "366 BC or later"), ("before 323 BC", "323 BC or earlier")),
    ),
    Rule(
        "T12",
        "A split year",
        "Two consecutive years joined by a slash, the second possibly written short: 366/5 BC. "
        "Read as one Attic civic year from midsummer to midsummer, or (split_year = none) as one "
        "of the two years, marked uncertain. A lower second year can only be BC.",
        ("split_year",),
        (("366/5 BC", "366–365 BC"), ("366/5", "366–365 BC"), ("AD 14/15", "AD 14–15")),
    ),
    Rule(
        "T13",
        "An Olympiad",
        "Ol. or Olympiad with its number, and optionally its year 1 to 4. Olympiad 1 year 1 is "
        "776/5 BC; each Olympiad spans four years from midsummer.",
        (),
        (("Ol. 100.1", "380–379 BC"), ("Ol. 100", "380–376 BC")),
    ),
    Rule(
        "T14",
        "A named period",
        'A period from the period table, ignoring case and a trailing "period" or "era". The '
        "built-in table holds conventional dates; a project should supply its own (periods).",
        ("periods",),
        (("Classical", "480–323 BC"), ("Hellenistic period", "323–31 BC")),
    ),
    Rule(
        "T15",
        "No era",
        "A date that needs an era and has none is ambiguous, with both readings listed, unless "
        "default_era is set or only one era fits (366/5 can only be BC).",
        ("default_era",),
        (("4th c.", "ambiguous"), ("350", "ambiguous")),
    ),
    Rule(
        "T16",
        "Unreadable",
        "Anything no rule reads, or that a rule finds impossible (366/7 BC, Olympiad 100 year 5, "
        "a range that ends before it starts), with the reason.",
        (),
        (("Hekatomnid?", "unreadable"), ("366/7 BC", "unreadable"), ("350–400 BC", "unreadable")),
    ),
)

BY_ID = {r.id: r for r in RULES}
