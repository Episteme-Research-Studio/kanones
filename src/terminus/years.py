"""Years as historians count them, and as EDTF writes them.

Historical years have no year 0: 1 BC is followed by AD 1. They are held as signed
integers, -350 for 350 BC. EDTF (ISO 8601-2) counts astronomically, with a year 0 for
1 BC, so 350 BC is written -0349. Every conversion goes through the two functions
below, so the year-0 error cannot creep in anywhere else.
"""

from __future__ import annotations

DASH = "\u2013"


def to_astronomical(year: int) -> int:
    """Return the astronomical year (1 BC = 0) for a historical year (1 BC = -1)."""
    if year == 0:
        raise ValueError("there is no year 0 in historical numbering")
    return year + 1 if year < 0 else year


def from_astronomical(year: int) -> int:
    """Return the historical year for an astronomical year."""
    return year - 1 if year <= 0 else year


def add(year: int, n: int) -> int:
    """Return the historical year n years after (or before, if n < 0) a historical year."""
    return from_astronomical(to_astronomical(year) + n)


def span(start: int, end: int) -> int:
    """Return the number of years from start to end, both included."""
    return to_astronomical(end) - to_astronomical(start) + 1


def label_year(year: int) -> str:
    """Return a year in words: 350 BC, AD 14."""
    return f"{-year} BC" if year < 0 else f"AD {year}"


def label_range(start: int | None, end: int | None) -> str:
    """Return a range in words: 400–301 BC, AD 301–400, 27 BC–AD 14, 366 BC or later."""
    if start is None and end is None:
        raise ValueError("a range needs at least one end")
    if end is None:
        return f"{label_year(start)} or later"  # type: ignore[arg-type]
    if start is None:
        return f"{label_year(end)} or earlier"
    if start == end:
        return label_year(start)
    if end < 0:
        return f"{-start}{DASH}{-end} BC"
    if start > 0:
        return f"AD {start}{DASH}{end}"
    return f"{label_year(start)}{DASH}{label_year(end)}"


def edtf_year(year: int) -> str:
    """Return a historical year in EDTF form: 350 BC is -0349, AD 14 is 0014."""
    a = to_astronomical(year)
    return f"-{-a:04d}" if a < 0 else f"{a:04d}"


def edtf_range(
    start: int | None, end: int | None, *, uncertain: bool = False, approximate: bool = False
) -> str:
    """Return a range in EDTF Level 1 form, with ? (uncertain), ~ (approximate) or % (both)."""
    mark = "%" if uncertain and approximate else "?" if uncertain else "~" if approximate else ""
    first = ".." if start is None else edtf_year(start) + mark
    last = ".." if end is None else edtf_year(end) + mark
    return first if start == end else f"{first}/{last}"
