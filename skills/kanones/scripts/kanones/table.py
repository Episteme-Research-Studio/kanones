"""Tables: read a CSV, add Kanones's columns beside the date column, write a new CSV.

The original columns are kept as they were, in their order; the new columns are named
after the date column (``date_status``, ``date_start``, ...), so several date columns can
be read one after another. Kanones never writes over its input file.
"""

from __future__ import annotations

import csv
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from .errors import InputError
from .dates.read import COLUMNS, reader
from .settings import DEFAULT, Settings
from .dates.weights import OUTSIDE, Slice, weights


def _new_columns(column: str, slices: Sequence[Slice] | None) -> list[str]:
    names = [f"{column}_{c}" for c in COLUMNS]
    if slices:
        names += [f"{column}_w_{s.label}" for s in slices] + [f"{column}_w_{OUTSIDE}"]
    return names


def date_rows(
    header: Sequence[str],
    rows: Sequence[dict[str, str]],
    column: str,
    settings: Settings = DEFAULT,
    slices: tuple[Slice, ...] | None = None,
) -> tuple[list[str], list[dict[str, str]]]:
    """Return the header and rows with Kanones's columns added after the date column's row data."""
    if column not in header:
        raise InputError(f"no column {column!r}; the columns are: {', '.join(header)}")
    added = _new_columns(column, slices)
    for name in added:
        if name in header:
            raise InputError(f"the table already has a column {name!r}; rename it or read another column")
    r = reader(settings)
    out: list[dict[str, str]] = []
    for row in rows:
        d = r.read(row.get(column) or "")
        new = dict(row) | d.as_row(column)
        if slices:
            w = weights(d, slices)
            for s in [*(x.label for x in slices), OUTSIDE]:
                new[f"{column}_w_{s}"] = f"{w[s]:.6f}" if w else ""
        out.append(new)
    return [*header, *added], out


def date_table(
    source: str | Path,
    target: str | Path,
    column: str,
    settings: Settings = DEFAULT,
    slices: tuple[Slice, ...] | None = None,
) -> dict[str, int]:
    """Read the date column of a CSV, write the CSV with the new columns, and count the statuses."""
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
    out_header, out_rows = date_rows(header, rows, column, settings, slices)
    with dst.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=out_header, lineterminator="\n")
        w.writeheader()
        w.writerows(out_rows)
    counts = Counter(row[f"{column}_status"] for row in out_rows)
    return {s: counts.get(s, 0) for s in ("read", "ambiguous", "unreadable", "empty")}
