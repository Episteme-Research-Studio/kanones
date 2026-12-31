"""Tables: read a CSV, add Kanones's columns beside the date and measure columns, write a new CSV.

The original columns are kept as they were, in their order; the new columns are named after
the column they read (``date_status``, ``date_start``, ...; ``length_status``, ``length_low``,
...), so several columns can be read at once. Kanones never writes over its input file.
"""

from __future__ import annotations

import csv
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from .dates.read import COLUMNS as DATE_COLUMNS
from .dates.read import reader
from .dates.weights import OUTSIDE, Slice, weights
from .errors import InputError
from .measures.read import COLUMNS as MEASURE_COLUMNS
from .measures.read import measure_reader
from .settings import DEFAULT, Settings

STATUSES = ("read", "ambiguous", "unreadable", "empty")


def _added(dates: Sequence[str], measures: Sequence[str], slices: Sequence[Slice] | None) -> list[str]:
    names: list[str] = []
    for column in dates:
        names += [f"{column}_{c}" for c in DATE_COLUMNS]
        if slices:
            names += [f"{column}_w_{s.label}" for s in slices] + [f"{column}_w_{OUTSIDE}"]
    for column in measures:
        names += [f"{column}_{c}" for c in MEASURE_COLUMNS]
    return names


def annotate_rows(  # noqa: PLR0913 -- options are keyword-only
    header: Sequence[str],
    rows: Sequence[dict[str, str]],
    *,
    dates: Sequence[str] = (),
    measures: Sequence[str] = (),
    settings: Settings = DEFAULT,
    slices: tuple[Slice, ...] | None = None,
) -> tuple[list[str], list[dict[str, str]]]:
    """Return the header and rows with Kanones's columns added after the original ones."""
    if not dates and not measures:
        raise InputError("name at least one date or measure column")
    for column in (*dates, *measures):
        if column not in header:
            raise InputError(f"no column {column!r}; the columns are: {', '.join(header)}")
    added = _added(dates, measures, slices)
    for name in added:
        if name in header:
            raise InputError(f"the table already has a column {name!r}; rename it or read another column")
    dr, mr = reader(settings), measure_reader(settings)
    out: list[dict[str, str]] = []
    for row in rows:
        new = dict(row)
        for column in dates:
            d = dr.read(row.get(column) or "")
            new |= d.as_row(column)
            if slices:
                w = weights(d, slices)
                for s in [*(x.label for x in slices), OUTSIDE]:
                    new[f"{column}_w_{s}"] = f"{w[s]:.6f}" if w else ""
        for column in measures:
            new |= mr.read(row.get(column) or "").as_row(column)
        out.append(new)
    return [*header, *added], out


def annotate_table(  # noqa: PLR0913 -- options are keyword-only
    source: str | Path,
    target: str | Path,
    *,
    dates: Sequence[str] = (),
    measures: Sequence[str] = (),
    settings: Settings = DEFAULT,
    slices: tuple[Slice, ...] | None = None,
) -> dict[str, dict[str, int]]:
    """Read the named columns of a CSV, write it with the new columns, and count the statuses per column."""
    src, dst = Path(source), Path(target)
    if dst.exists() and dst.resolve() == src.resolve():
        raise InputError(f"{dst.name}: writing there would overwrite the input; choose another file")
    with src.open(encoding="utf-8-sig", newline="") as fh:
        lines = list(csv.reader(fh))
    if not lines:
        raise InputError(f"{src.name} is empty")
    header, body = lines[0], lines[1:]
    rows: list[dict[str, str]] = []
    for n, line in enumerate(body, start=2):
        if len(line) != len(header):
            raise InputError(
                f"{src.name}: row {n} has {len(line)} field(s), but the header has {len(header)}"
            )
        rows.append(dict(zip(header, line, strict=True)))
    out_header, out_rows = annotate_rows(
        header, rows, dates=dates, measures=measures, settings=settings, slices=slices
    )
    with dst.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=out_header, lineterminator="\n")
        w.writeheader()
        w.writerows(out_rows)
    result: dict[str, dict[str, int]] = {}
    for column in (*dates, *measures):
        counts = Counter(row[f"{column}_status"] for row in out_rows)
        result[column] = {s: counts.get(s, 0) for s in STATUSES}
    return result
