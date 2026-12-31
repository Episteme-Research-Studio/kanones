"""The rulebook: every rule, what it reads, the settings that change it, and examples.

Rules T01-T16 read dates; rules M01-M12 read measures.

This registry is the single source of ``RULES.md`` (``python tools/build_docs.py``) and of
``kanones explain``. Every example is a test: the reading of its text must give the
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

MEASURE_RULES: tuple[Rule, ...] = (
    Rule(
        "M01",
        "A quantity and a unit",
        "A number and the name of a unit, in English, transliterated Greek or Latin, singular or "
        "plural. A unit alone counts as one; the metal (of silver, of gold) is left aside.",
        (),
        (("3 Attic stades", "529.2–532.8 m"), ("Attic foot", "0.2940–0.2960 m")),
    ),
    Rule(
        "M02",
        "Fractions and number words",
        "Fractions (1/2, 1 1/2, ½), and quantities in words: a, an, one to twelve, half a.",
        (),
        (("1½ Roman feet", "0.4410–0.4455 m"), ("half a mina, Attic", "210.0–216.5 g")),
    ),
    Rule(
        "M03",
        "A named standard",
        "The standard written beside the unit, anywhere in the expression: Attic (Athenian, "
        "Euboic), Doric, Samian, Olympic, Roman, Aeginetan, Corinthian, Chian (Rhodian).",
        (),
        (("3 stades, Doric", "585.0–590.4 m"), ("3 Rhodian tetradrachms", "45.60–46.80 g")),
    ),
    Rule(
        "M04",
        "A compound quantity",
        "Several quantities of one standard and one kind of measure, added: 3 feet 4 dactyls; "
        "2 talents 3,000 drachms.",
        (),
        (("3 Doric feet 4 dactyls", "1.056–1.066 m"), ("2 talents 3,000 drachms, Attic", "63.00–64.95 kg")),
    ),
    Rule(
        "M05",
        "A range",
        'Two quantities joined by a dash or "to": from the low value of the first to the high '
        "value of the second.",
        (),
        (("30–40 Attic stades", "5.292–7.104 km"),),
    ),
    Rule(
        "M06",
        "Circa",
        '"c.", "ca.", "circa", "about" widen the range by circa_percent on each side.',
        ("circa_percent",),
        (("c. 30 Attic stades", "4.763–5.861 km"),),
    ),
    Rule(
        "M07",
        "Uncertain",
        'A "?" marks the reading uncertain; the values do not change.',
        (),
        (("30 Attic stades?", "5.292–5.328 km"),),
    ),
    Rule(
        "M08",
        "Areas and volumes from the foot",
        "Areas are squares of the standard's foot (a Roman iugerum is 28,800 square feet); Roman "
        "volumes are fractions of the cubic foot (an amphora quadrantal is one cubic foot, a "
        "sextarius 1/48). Attic volumes rest on the kotyle.",
        (),
        (("1 iugerum", "2489–2540 m²"), ("3 sextarii", "1.588–1.637 l")),
    ),
    Rule(
        "M09",
        "The standard's range",
        "Every value is the quantity times the unit's exact factor times the low and the high "
        "modern value of the standard's base unit, as given in the table of standards with its "
        "source. A project may give its own values (standards).",
        ("standards",),
        (("20 Roman miles", "29.40–29.70 km"), ("12 librae", "3.924–3.948 kg")),
    ),
    Rule(
        "M10",
        "No standard named",
        "A unit used by several standards (a foot, a stade, a stater) is ambiguous, with every "
        "reading listed, unless only one standard has it (iugerum, medimnos) or the setting for "
        "its kind of measure names one.",
        ("length_system", "volume_system", "weight_system"),
        (("3 stades", "ambiguous"), ("20 m.p.", "29.40–29.70 km")),
    ),
    Rule(
        "M11",
        "One word, two kinds of measure",
        "A word that names a length and an area (plethron, actus) or a length and a weight "
        "(uncia) is ambiguous, with every reading listed.",
        (),
        (("3 Attic plethra", "ambiguous"), ("an uncia", "ambiguous")),
    ),
    Rule(
        "M12",
        "Unreadable",
        "Anything no rule reads, or that cannot be one measure: an unknown word, two standards, "
        "units of no single standard, a range that runs backwards, a quantity without a unit.",
        (),
        (("3 bananas", "unreadable"), ("3 Roman stades", "unreadable"), ("3 feet 2 drachms", "unreadable")),
    ),
)

BY_ID = {r.id: r for r in (*RULES, *MEASURE_RULES)}
