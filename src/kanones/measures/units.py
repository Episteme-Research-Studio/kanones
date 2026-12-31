"""The two tables of measures: standards and units.

Standards give the modern value of each base unit, as a range, with its source; units give
each ancient unit as an exact multiple of its base.

Both tables are CSV files shipped with the package, and the R package reads the same
files, so a value lives in one place. A project may replace the standards' values with
its own (``standards`` setting), for instance an Attic foot of 0.308 m.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path

from ..errors import InputError

DIMENSIONS = ("length", "area", "volume", "weight")
SYSTEMS: dict[str, tuple[str, ...]] = {
    "length": ("attic", "doric", "olympic", "roman", "samian"),
    "volume": ("attic", "roman"),
    "weight": ("aeginetan", "attic", "chian", "corinthian", "roman"),
}
SYSTEM_WORDS = {
    "attic": "attic",
    "athenian": "attic",
    "euboic": "attic",
    "doric": "doric",
    "samian": "samian",
    "olympic": "olympic",
    "roman": "roman",
    "aeginetan": "aeginetan",
    "aiginetan": "aeginetan",
    "corinthian": "corinthian",
    "chian": "chian",
    "rhodian": "chian",
}


@dataclass(frozen=True)
class Standard:
    """The modern value of one base unit on one standard, as written in the table (low and high)."""

    system: str
    dimension: str
    base: str
    low: str
    high: str
    unit: str
    name: str
    source: str
    status: str


@dataclass(frozen=True)
class Unit:
    """An ancient unit: an exact multiple (factor) of its base, on one or more standards."""

    dimension: str
    systems: tuple[str, ...]
    unit: str
    names: tuple[str, ...]
    factor: str
    of: str

    @property
    def factor_value(self) -> float:
        """The factor as a number (1/16 is 0.0625)."""
        num, _, den = self.factor.partition("/")
        return float(num) / float(den) if den else float(num)

    @property
    def power(self) -> int:
        """1 for the base itself, 2 for squares of a foot, 3 for cubes."""
        return int(self.of.partition("^")[2] or 1)


def _rows(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(text)))


def _data(name: str) -> str:
    return (files("kanones.measures") / name).read_text(encoding="utf-8")


def built_in_standards() -> dict[tuple[str, str], Standard]:
    """The built-in standards, by (system, dimension)."""
    out = {}
    for r in _rows(_data("standards.csv")):
        s = Standard(
            r["system"],
            r["dimension"],
            r["base"],
            r["low"],
            r["high"],
            r["unit"],
            r["name"],
            r["source"],
            r["status"],
        )
        out[(s.system, s.dimension)] = s
    return out


def built_in_units() -> tuple[Unit, ...]:
    """The built-in units."""
    return tuple(
        Unit(
            r["dimension"],
            tuple(r["systems"].split(" ")),
            r["unit"],
            tuple(r["names"].split("|")),
            r["factor"],
            r["of"],
        )
        for r in _rows(_data("units.csv"))
    )


def _positive(value: str, row: int, column: str) -> str:
    v = value.strip()
    try:
        x = float(v)
    except ValueError:
        raise InputError(f"row {row}, column {column!r}: {value!r} is not a number") from None
    if not x > 0:
        raise InputError(f"row {row}, column {column!r}: must be above 0, not {v}")
    return v


def load_standards(
    path: str | Path, base: dict[tuple[str, str], Standard]
) -> dict[tuple[str, str], Standard]:
    """Replace standards' low, high and source with a CSV's (system, dimension, low, high, source)."""
    p = Path(path)
    out = dict(base)
    with p.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for column in ("system", "dimension", "low", "high", "source"):
            if column not in (reader.fieldnames or ()):
                raise InputError(f"{p.name}: missing column {column!r}")
        for row, line in enumerate(reader, start=2):
            key = ((line["system"] or "").strip(), (line["dimension"] or "").strip())
            if key not in base:
                raise InputError(f"{p.name}: row {row}: no standard {key[0]!r} for {key[1]}")
            try:
                low, high = (
                    _positive(line["low"] or "", row, "low"),
                    _positive(line["high"] or "", row, "high"),
                )
            except InputError as e:
                raise InputError(f"{p.name}: {e}") from None
            if float(high) < float(low):
                raise InputError(f"{p.name}: row {row}: high {high} is below low {low}")
            source = (line["source"] or "").strip()
            if not source:
                raise InputError(
                    f"{p.name}: row {row}, column 'source' is empty: say where the value comes from"
                )
            b = base[key]
            out[key] = Standard(
                b.system, b.dimension, b.base, low, high, b.unit, b.name, source, "given by the user"
            )
    return out
