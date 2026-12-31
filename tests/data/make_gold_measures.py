"""Write gold_measures.csv: measure expressions and their expected readings, worked out here.

Like make_gold.py, this does not import the package: the base values are typed here from
the table of standards, and the arithmetic is done afresh, so the set checks the code.

    python tests/data/make_gold_measures.py
"""

from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).parent

FOOT = {
    "Attic": (0.294, 0.296),
    "Doric": (0.325, 0.328),
    "Samian": (0.348, 0.35),
    "Olympic": (0.3204, 0.3205),
    "Roman": (0.294, 0.297),
}
DRACHM = {"Attic": (4.2, 4.33), "Aeginetan": (6.1, 6.2), "Corinthian": (2.87, 2.91), "Chian": (3.8, 3.9)}
LIBRA = (327.0, 329.0)
KOTYLE = (0.26, 0.28)
CODE = {
    "Attic": "attic",
    "Doric": "doric",
    "Samian": "samian",
    "Olympic": "olympic",
    "Roman": "roman",
    "Aeginetan": "aeginetan",
    "Corinthian": "corinthian",
    "Chian": "chian",
}

rows: list[list[str]] = []


def g(x: float) -> str:
    return f"{x:.6g}"


def add(text: str, low: float, high: float, unit: str, system: str, dimension: str, rules: str) -> None:  # noqa: PLR0913, PLR0917
    rows.append([text, "read", g(low), g(high), unit, CODE[system], dimension, rules])


# lengths on every Greek standard, named
for name, (lo, hi) in FOOT.items():
    if name == "Roman":
        continue
    for n, word, factor in (
        (3, "stades", 600),
        (1, "foot", 1),
        (5, "feet", 1),
        (12, "dactyls", 1 / 16),
        (4, "cubits", 3 / 2),
        (2, "fathoms", 6),
        (100, "stadia", 600),
    ):
        add(f"{n} {name} {word}", n * factor * lo, n * factor * hi, "m", name, "length", "M01 M03 M09")
    add(f"2 {name} parasangs", 2 * 18000 * lo, 2 * 18000 * hi, "m", name, "length", "M01 M03 M09")
# Roman lengths, named and unnamed
lo, hi = FOOT["Roman"]
for n, word, factor in (
    (3, "Roman feet", 1),
    (20, "Roman miles", 5000),
    (12, "Roman digits", 1 / 16),
    (4, "Roman paces", 5),
    (2, "Roman leagues", 7500),
    (10, "Roman cubits", 3 / 2),
):
    add(f"{n} {word}", n * factor * lo, n * factor * hi, "m", "Roman", "length", "M01 M03 M09")
for n, word, factor in (
    (3, "pedes", 1),
    (20, "m.p.", 5000),
    (5, "passus", 5),
    (2, "leugae", 7500),
    (6, "perticae", 10),
    (8, "digiti", 1 / 16),
    (1, "palmipes", 5 / 4),
):
    add(f"{n} {word}", n * factor * lo, n * factor * hi, "m", "Roman", "length", "M01 M09 M10")
# Roman areas (squares of the foot)
for n, word, factor in (
    (1, "iugerum", 28800),
    (3, "iugera", 28800),
    (2, "heredia", 57600),
    (1, "centuria", 5760000),
    (5, "actus quadratus", 14400),
):
    add(f"{n} {word}", n * factor * lo * lo, n * factor * hi * hi, "m2", "Roman", "area", "M01 M08 M09 M10")
# Roman volumes (fractions of the cubic foot, in litres)
for n, word, factor in (
    (3, "sextarii", 1 / 48),
    (1, "congius", 1 / 8),
    (2, "modii", 1 / 3),
    (1, "amphora", 1),
    (4, "heminae", 1 / 96),
    (1, "culleus", 20),
):
    add(
        f"{n} {word}",
        n * factor * lo * lo * lo * 1000,
        n * factor * hi * hi * hi * 1000,
        "l",
        "Roman",
        "volume",
        "M01 M08 M09 M10",
    )
# Attic volumes (on the kotyle)
for n, word, factor in (
    (1, "kotyle", 1),
    (3, "choes", 12),
    (2, "metretai", 144),
    (10, "medimnoi", 192),
    (6, "choinikes", 4),
    (1, "hekteus", 32),
):
    add(f"{n} {word}", n * factor * KOTYLE[0], n * factor * KOTYLE[1], "l", "Attic", "volume", "M01 M09 M10")
for n, word, factor in (
    (2, "Attic choes", 12),
    (1, "Attic kotyle", 1),
    (4, "Attic xestai", 2),
    (1, "Attic medimnos", 192),
):
    add(f"{n} {word}", n * factor * KOTYLE[0], n * factor * KOTYLE[1], "l", "Attic", "volume", "M01 M03 M09")
# more Greek lengths
for name, (lo, hi) in FOOT.items():
    if name == "Roman":
        continue
    for n, word, factor in (
        (3, "palms", 1 / 4),
        (2, "spans", 3 / 4),
        (1, "akaina", 10),
        (8, "kondyloi", 1 / 8),
    ):
        add(f"{n} {name} {word}", n * factor * lo, n * factor * hi, "m", name, "length", "M01 M03 M09")
    add(f"{name} 6 stades", 6 * 600 * lo, 6 * 600 * hi, "m", name, "length", "M01 M03 M09")
# weights on every Greek standard, named
for name, (lo, hi) in DRACHM.items():
    for n, word, factor in (
        (1, "drachm", 1),
        (5, "drachmas", 1),
        (6, "obols", 1 / 6),
        (1, "hemidrachm", 1 / 2),
    ):
        add(f"{n} {name} {word}", n * factor * lo, n * factor * hi, "g", name, "weight", "M01 M03 M09")
    if name != "Corinthian":
        for n, word, factor in ((2, "minas", 100), (1, "talent", 6000), (3, "tetradrachms", 4)):
            add(f"{n} {name} {word}", n * factor * lo, n * factor * hi, "g", name, "weight", "M01 M03 M09")
add("1 Aeginetan stater", 2 * 6.1, 2 * 6.2, "g", "Aeginetan", "weight", "M01 M03 M09")
add("1 Corinthian stater", 3 * 2.87, 3 * 2.91, "g", "Corinthian", "weight", "M01 M03 M09")
# Roman weights
for n, word, factor in ((12, "librae", 1), (1, "libra", 1), (3, "semisses", 1 / 2), (6, "sextantes", 1 / 6)):
    add(f"{n} {word}", n * factor * LIBRA[0], n * factor * LIBRA[1], "g", "Roman", "weight", "M01 M09 M10")
for n, word, factor in (
    (2, "Roman librae", 1),
    (1, "Roman pound", 1),
    (4, "Roman triens", 1 / 3),
    (2, "Roman quadrantes", 1 / 4),
):
    add(f"{n} {word}", n * factor * LIBRA[0], n * factor * LIBRA[1], "g", "Roman", "weight", "M01 M03 M09")
for n, word, factor in ((2, "Roman sextarii", 1 / 48), (3, "Roman congii", 1 / 8)):
    lo, hi = FOOT["Roman"]
    add(
        f"{n} {word}",
        n * factor * lo * lo * lo * 1000,
        n * factor * hi * hi * hi * 1000,
        "l",
        "Roman",
        "volume",
        "M01 M03 M08 M09",
    )
# compounds and ranges
add("3 Doric feet 4 dactyls", 3.25 * 0.325, 3.25 * 0.328, "m", "Doric", "length", "M01 M03 M04 M09")
add("2 talents 3,000 drachms, Attic", 15000 * 4.2, 15000 * 4.33, "g", "Attic", "weight", "M01 M03 M04 M09")
add("30–40 Attic stades", 30 * 600 * 0.294, 40 * 600 * 0.296, "m", "Attic", "length", "M01 M03 M05 M09")
add("5–7 Roman miles", 5 * 5000 * 0.294, 7 * 5000 * 0.297, "m", "Roman", "length", "M01 M03 M05 M09")
add("3 to 4 Aeginetan minas", 300 * 6.1, 400 * 6.2, "g", "Aeginetan", "weight", "M01 M03 M05 M09")
add(
    "2–3 iugera",
    2 * 28800 * 0.294 * 0.294,
    3 * 28800 * 0.297 * 0.297,
    "m2",
    "Roman",
    "area",
    "M01 M05 M08 M09 M10",
)
add("10 to 12 Roman miles", 10 * 5000 * 0.294, 12 * 5000 * 0.297, "m", "Roman", "length", "M01 M03 M05 M09")

ambiguous = [
    ("3 stades", "M10"),
    ("3 feet", "M10"),
    ("a stater", "M10"),
    ("2 talents", "M10"),
    ("5 drachms", "M10"),
    ("3 plethra", "M11"),
    ("an uncia", "M11"),
    ("3 Attic plethra", "M11"),
    ("2 actus", "M11"),
]
unreadable = [
    "3 bananas",
    "3 Ionic feet",
    "3 Roman stades",
    "3 Attic Roman feet",
    "40–30 Attic stades",
    "3 feet 2 drachms",
    "3",
    "Attic",
    "3 feet 4",
    "3 feet feet",
    "0 feet",
    "3 Roman medimnoi",
]

with (HERE / "gold_measures.csv").open("w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(["text", "status", "low", "high", "unit", "system", "dimension", "rules"])
    w.writerows(rows)
    for text, rule in ambiguous:
        w.writerow([text, "ambiguous", "", "", "", "", "", rule])
    for text in unreadable:
        w.writerow([text, "unreadable", "", "", "", "", "", "M12"])
print(len(rows) + len(ambiguous) + len(unreadable), "rows")
