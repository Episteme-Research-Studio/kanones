"""Spread read dates over time slices: aoristic weights, every year of a range equally likely.

A date's weight in a slice is the share of its years that fall in the slice; the years
outside every slice go to ``outside``, so a date's weights always sum to 1. Weights are
rounded to six decimals. Open, ambiguous and unreadable dates get no weights.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

from ..errors import InputError
from .read import Dating
from .years import span, to_astronomical

OUTSIDE = "outside"


@dataclass(frozen=True)
class Slice:
    """A time slice with inclusive historical years."""

    label: str
    start: int
    end: int


def slices_from(items: Iterable[tuple[str, int, int]]) -> tuple[Slice, ...]:
    """Check and sort time slices given as (label, start, end); they may not overlap."""
    out = sorted((Slice(label, start, end) for label, start, end in items), key=lambda s: s.start)
    if not out:
        raise InputError("give at least one slice")
    seen: set[str] = set()
    for s in out:
        if s.label == OUTSIDE:
            raise InputError(f"the slice label {OUTSIDE!r} is reserved for years outside every slice")
        if s.label in seen:
            raise InputError(f"the slice {s.label!r} is named twice")
        seen.add(s.label)
        if 0 in (s.start, s.end):
            raise InputError(f"the slice {s.label!r}: there is no year 0 (use -1 for 1 BC)")
        if s.end < s.start:
            raise InputError(f"the slice {s.label!r} ends before it starts")
    for a, b in pairwise(out):
        if b.start <= a.end:
            raise InputError(f"the slice {b.label!r} overlaps {a.label!r}")
    return tuple(out)


def _int(value: str, row: int, column: str) -> int:
    try:
        return int(value.strip())
    except ValueError:
        raise InputError(f"row {row}, column {column!r}: {value!r} is not a whole year") from None


def load_slices(path: str | Path) -> tuple[Slice, ...]:
    """Read time slices from a CSV with the columns label, start, end (historical years)."""
    p = Path(path)
    with p.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for column in ("label", "start", "end"):
            if column not in (reader.fieldnames or ()):
                raise InputError(f"{p.name}: missing column {column!r}")
        items: list[tuple[str, int, int]] = []
        for row, line in enumerate(reader, start=2):
            label = (line["label"] or "").strip()
            if not label:
                raise InputError(f"{p.name}: row {row}, column 'label' is empty")
            items.append(
                (label, _int(line["start"] or "", row, "start"), _int(line["end"] or "", row, "end"))
            )
    try:
        return slices_from(items)
    except InputError as e:
        raise InputError(f"{p.name}: {e}") from None


def _overlap(a0: int, a1: int, b0: int, b1: int) -> int:
    lo, hi = max(to_astronomical(a0), to_astronomical(b0)), min(to_astronomical(a1), to_astronomical(b1))
    return max(0, hi - lo + 1)


def weights(dating: Dating, slices: tuple[Slice, ...]) -> dict[str, float]:
    """Return the date's weight in each slice and outside them all, or {} if it has no closed range."""
    if dating.status != "read" or dating.start is None or dating.end is None:
        return {}
    total = span(dating.start, dating.end)
    out = {s.label: round(_overlap(dating.start, dating.end, s.start, s.end) / total, 6) for s in slices}
    inside = sum(_overlap(dating.start, dating.end, s.start, s.end) for s in slices)
    out[OUTSIDE] = round((total - inside) / total, 6)
    return out
