"""Named periods: a small built-in table, or the user's own (for example drawn from PeriodO).

Period names are compared in their normalised form, without a trailing "period" or
"era", so that "Classical", "classical period" and "the Classical era" are one entry.
The built-in table holds conventional dates and says so in every reason: scholars
differ on these bounds, and a project that cares should supply its own table.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from ..errors import InputError
from .normalise import normalise

STUDIO = "the built-in table of conventional dates"


@dataclass(frozen=True)
class Period:
    """A named period with inclusive historical years and the source of its definition."""

    name: str
    start: int
    end: int
    source: str


BUILT_IN: tuple[Period, ...] = tuple(
    Period(name, start, end, STUDIO)
    for name, start, end in (
        ("Geometric", -900, -700),
        ("Archaic", -700, -480),
        ("Classical", -480, -323),
        ("Early Classical", -480, -450),
        ("High Classical", -450, -400),
        ("Late Classical", -400, -323),
        ("Hellenistic", -323, -31),
        ("Early Hellenistic", -323, -200),
        ("Middle Hellenistic", -200, -100),
        ("Late Hellenistic", -100, -31),
        ("Augustan", -27, 14),
        ("Julio-Claudian", -27, 68),
        ("Flavian", 69, 96),
        ("Trajanic", 98, 117),
        ("Hadrianic", 117, 138),
        ("Antonine", 138, 192),
        ("Severan", 193, 235),
        ("Roman Imperial", -27, 284),
    )
)

_SUFFIX = re.compile(r"\s+(?:period|era)$")


def key(name: str) -> str:
    """Return the form in which period names are compared."""
    return _SUFFIX.sub("", normalise(name))


class Periods:
    """A lookup table of periods by name."""

    def __init__(self, periods: Iterable[Period]) -> None:
        self._by: dict[str, Period] = {}
        for p in periods:
            self._by[key(p.name)] = p

    def find(self, text: str) -> Period | None:
        """Return the period of that name (already normalised or not), or None."""
        return self._by.get(key(text))

    def __len__(self) -> int:
        return len(self._by)


def _year(value: str, row: int, column: str) -> int:
    try:
        year = int(value.strip())
    except ValueError:
        raise InputError(f"row {row}, column {column!r}: {value!r} is not a whole year") from None
    if year == 0:
        raise InputError(f"row {row}, column {column!r}: there is no year 0 (use -1 for 1 BC)")
    return year


def load_periods(path: str | Path) -> Periods:
    """Read a CSV of periods with the columns name, start, end, source (historical years)."""
    p = Path(path)
    with p.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for column in ("name", "start", "end", "source"):
            if column not in (reader.fieldnames or ()):
                raise InputError(f"{p.name}: missing column {column!r}")
        out: list[Period] = []
        seen: set[str] = set()
        for row, line in enumerate(reader, start=2):
            name, source = (line["name"] or "").strip(), (line["source"] or "").strip()
            if not name:
                raise InputError(f"{p.name}: row {row}, column 'name' is empty")
            if not source:
                raise InputError(
                    f"{p.name}: row {row}, column 'source' is empty: say where the dates come from"
                )
            start, end = _year(line["start"] or "", row, "start"), _year(line["end"] or "", row, "end")
            if end < start:
                raise InputError(f"{p.name}: row {row}: end {end} is before start {start}")
            if key(name) in seen:
                raise InputError(f"{p.name}: row {row}: the period {name!r} is already in the table")
            seen.add(key(name))
            out.append(Period(name, start, end, source))
    return Periods(out)
