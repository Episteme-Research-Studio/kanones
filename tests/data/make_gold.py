"""Write gold.csv: expressions and their expected readings, worked out here without Terminus.

The arithmetic below is deliberately independent of the package (no import from it), so
that the gold set checks the code rather than repeating it. Run it only to extend the set;
the CSV is committed, and both the Python and the R tests read it.

    python tests/data/make_gold.py
"""

from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).parent
D = "\u2013"


def lab(a: int | None, b: int | None) -> str:
    """Label a range, independently of terminus.years."""

    def one(y: int) -> str:
        return f"{-y} BC" if y < 0 else f"AD {y}"

    if b is None:
        return f"{one(a)} or later"  # type: ignore[arg-type]
    if a is None:
        return f"{one(b)} or earlier"
    if a == b:
        return one(a)
    if b < 0:
        return f"{-a}{D}{-b} BC"
    if a > 0:
        return f"AD {a}{D}{b}"
    return f"{one(a)}{D}{one(b)}"


def ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }".replace(" ", "")


rows: list[tuple[str, str, int | None, int | None, str]] = []


def add(text: str, a: int | None, b: int | None, rules: str) -> None:
    rows.append((text, "read", a, b, rules))


# T01 years and T03 circa (25 years), both eras
for y in (1, 14, 99, 100, 350, 480, 776):
    add(f"{y} BC", -y, -y, "T01")
    add(f"AD {y}", y, y, "T01")
for y in (50, 323, 480):
    add(f"c. {y} BC", -(y + 25), -(y - 25), "T01 T03")
    add(f"c. AD {y}", y - 25, y + 25, "T01 T03")
# T02 signed numbers (historical)
for y in (1, 350, 1200):
    add(f"-{y}", -y, -y, "T02")
# T05 decades
for d in (10, 350, 490):
    add(f"{d}s BC", -(d + 9), -d, "T05")
    add(f"AD {d}s", d, d + 9, "T05")
# T06-T09 centuries and their parts, centuries 1-10 in both eras
for n in range(1, 11):
    o = ordinal(n)
    bc0, ad0 = -100 * n, 100 * (n - 1) + 1  # first year in time order

    def bc(k: int, n: int = n) -> int:
        return -(100 * n - k)

    def ad(k: int, ad0: int = ad0) -> int:
        return ad0 + k

    add(f"{o} c. BC", bc0, bc(99), "T06")
    add(f"{o} century AD", ad0, ad(99), "T06")
    for word, a, b in (("early", 0, 33), ("mid", 34, 66), ("late", 67, 99)):
        add(f"{word} {o} c. BC", bc(a), bc(b), "T06 T07")
        add(f"{word} {o} c. AD", ad(a), ad(b), "T06 T07")
    for i, (a, b) in enumerate(((0, 49), (50, 99)), start=1):
        add(f"{ordinal(i)} half of the {o} c. BC", bc(a), bc(b), "T06 T08")
    for i in range(1, 5):
        a, b = 25 * (i - 1), 25 * i - 1
        add(f"{ordinal(i)} quarter of the {o} c. AD", ad(a), ad(b), "T06 T09")
# T12 split years
for y in (480, 366, 101):
    first, second = str(y), str(y - 1)
    short = second[-1] if first[:-1] == second[:-1] else second[-2:]  # 366/5, but 480/79
    add(f"{y}/{short} BC", -y, -(y - 1), "T12")
    add(f"{y}/{y - 1}", -y, -(y - 1), "T12 T15")
# T13 Olympiads: year k of Olympiad n begins in (776 - 4(n-1) - (k-1)) BC
for n in (1, 75, 100, 111):
    for k in (1, 4):
        y = 776 - 4 * (n - 1) - (k - 1)
        add(f"Ol. {n}.{k}", -y, -(y - 1), "T13")
    y = 776 - 4 * (n - 1)
    add(f"Olympiad {n}", -y, -(y - 4), "T13")
# T10 ranges, T11 open ranges, T14 periods, T04 uncertain
add("400–350 BC", -400, -350, "T01 T10")
add("400 to 350 BC", -400, -350, "T01 T10")
add("450–25 BC", -450, -425, "T01 T10")
add("27 BC–AD 14", -27, 14, "T01 T10")
add("AD 14–37", 14, 37, "T01 T10")
add("400–350", -400, -350, "T01 T10 T15")  # only BC runs forwards
add("350–400", 350, 400, "T01 T10 T15")  # only AD runs forwards
add("4th–3rd c.", -400, -201, "T06 T10 T15")
add("3rd–4th c.", 201, 400, "T06 T10 T15")
add("4th–3rd c. BC", -400, -201, "T06 T10")
add("late 5th–early 4th c. BC", -433, -367, "T06 T07 T10")
add("Classical–Hellenistic", -480, -31, "T10 T14")
add("after 366 BC", -366, None, "T01 T11")
add("not before 366/5 BC", -365, None, "T11 T12")
add("before 323 BC", None, -323, "T01 T11")
add("t.a.q. AD 79", None, 79, "T01 T11")
add("Classical", -480, -323, "T14")
add("Late Classical", -400, -323, "T14")
add("Hellenistic period", -323, -31, "T14")
add("Augustan", -27, 14, "T14")
add("350 BC?", -350, -350, "T01 T04")
add("4th c. BC?", -400, -301, "T04 T06")

ambiguous = ["4th c.", "350", "c. 350", "350s", "early 4th century", "c. 4th century"]
unreadable = [
    "Hekatomnid",
    "366/7 BC",
    "350–400 BC",
    "0 BC",
    "0th c. BC",
    "Ol. 100.5",
    "-350 BC",
    "Classical BC",
    "350 BC AD",
    "sometime",
    "Ol.",
]

with (HERE / "gold.csv").open("w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(["text", "status", "start", "end", "label", "rules"])
    for text, status, start, end, rules in rows:
        w.writerow(
            [text, status, "" if start is None else start, "" if end is None else end, lab(start, end), rules]
        )
    for text in ambiguous:
        w.writerow([text, "ambiguous", "", "", "", "T15"])
    for text in unreadable:
        w.writerow([text, "unreadable", "", "", "", "T16"])
print(len(rows) + len(ambiguous) + len(unreadable), "rows")
