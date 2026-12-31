"""The conventions a scholar may reasonably set differently, with the rulebook's defaults.

Settings are kept in a flat ``kanones.toml`` beside the project's data. Every result
records the settings that produced it (``Settings.describe``), so that a reading can
always be reproduced.
"""

from __future__ import annotations

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Literal

from .errors import InputError

Parts = Literal["thirds", "quarters"]
Signed = Literal["historical", "astronomical"]
Era = Literal["BC", "AD"]
Split = Literal["attic", "none"]

_CHOICES: dict[str, tuple[str, ...]] = {
    "parts": ("thirds", "quarters"),
    "signed_numbers": ("historical", "astronomical"),
    "default_era": ("BC", "AD"),
    "split_year": ("attic", "none"),
}


_MEASURE_SYSTEMS: dict[str, tuple[str, ...]] = {
    "length": ("attic", "doric", "olympic", "roman", "samian"),
    "volume": ("attic", "roman"),
    "weight": ("aeginetan", "attic", "chian", "corinthian", "roman"),
}


@dataclass(frozen=True)
class Settings:
    """How Kanones reads the conventions on which scholars differ.

    Attributes:
        circa_years: Years added on each side of a year written with "c." (T03).
        parts: How "early", "mid" and "late" divide a century (T07).
        signed_numbers: Whether -350 is 350 BC (historical) or 351 BC (astronomical) (T02).
        default_era: The era for dates written without one; None leaves them ambiguous (T15).
        split_year: Whether 366/5 is an Attic civic year or simply one of two years (T12).
        open_inclusive: Whether "after 366 BC" includes 366 BC itself (T11).
        periods: A CSV of named periods replacing the built-in table, or None (T14).
        circa_percent: Per cent added on each side of a measure written with "c." (M06).
        length_system: The standard for lengths and areas written without one, or None (M10).
        volume_system: The standard for volumes written without one, or None (M10).
        weight_system: The standard for weights written without one, or None (M10).
        standards: A CSV replacing the built-in standards' values, or None (M09).
    """

    circa_years: int = 25
    parts: Parts = "thirds"
    signed_numbers: Signed = "historical"
    default_era: Era | None = None
    split_year: Split = "attic"
    open_inclusive: bool = True
    periods: str | None = None
    circa_percent: int = 10
    length_system: str | None = None
    volume_system: str | None = None
    weight_system: str | None = None
    standards: str | None = None

    def __post_init__(self) -> None:
        """Check every value, naming the setting at fault."""
        if (
            isinstance(self.circa_years, bool)
            or not isinstance(self.circa_years, int)
            or self.circa_years < 0
        ):
            raise InputError(
                f"circa_years must be a whole number of years, 0 or more, not {self.circa_years!r}"
            )
        for name, allowed in _CHOICES.items():
            value = getattr(self, name)
            if value is None and name == "default_era":
                continue
            if value not in allowed:
                raise InputError(f"{name} must be one of {', '.join(allowed)}, not {value!r}")
        if not isinstance(self.open_inclusive, bool):
            raise InputError(f"open_inclusive must be true or false, not {self.open_inclusive!r}")
        for name in ("periods", "standards"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, str):
                raise InputError(f"{name} must be the path of a CSV file, not {value!r}")
        p = self.circa_percent
        if isinstance(p, bool) or not isinstance(p, int) or p < 0:
            raise InputError(f"circa_percent must be a whole number of per cent, 0 or more, not {p!r}")
        for dimension, allowed in _MEASURE_SYSTEMS.items():
            value = getattr(self, f"{dimension}_system")
            if value is not None and value not in allowed:
                raise InputError(f"{dimension}_system must be one of {', '.join(allowed)}, not {value!r}")

    def describe(self) -> str:
        """Return every setting as one line, for reports and reasons."""
        shown = {
            "default_era": self.default_era or "none",
            "open_inclusive": "true" if self.open_inclusive else "false",
            "periods": self.periods or "built-in",
            "length_system": self.length_system or "none",
            "volume_system": self.volume_system or "none",
            "weight_system": self.weight_system or "none",
            "standards": self.standards or "built-in",
        }
        return "; ".join(f"{f.name} = {shown.get(f.name, getattr(self, f.name))}" for f in fields(self))


DEFAULT = Settings()
_NAMES = {f.name for f in fields(Settings)}


def settings_from(values: Mapping[str, object]) -> Settings:
    """Build settings from a mapping, rejecting unknown names."""
    for name in values:
        if name not in _NAMES:
            raise InputError(f"unknown setting {name!r}; known settings: {', '.join(sorted(_NAMES))}")
    return Settings(**values)  # type: ignore[arg-type]


def load_settings(path: str | Path) -> Settings:
    """Read settings from a flat TOML file. A relative ``periods`` path is taken from the file's folder."""
    p = Path(path)
    try:
        values = tomllib.loads(p.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise InputError(f"{p.name}: not valid TOML ({e})") from None
    for name, value in values.items():
        if isinstance(value, dict | list):
            raise InputError(f"{p.name}: settings are flat 'name = value' lines; {name!r} is a table or list")
    for name in ("periods", "standards"):
        given = values.get(name)
        if isinstance(given, str) and not Path(given).is_absolute():
            values[name] = str(p.parent / given)
    try:
        return settings_from(values)
    except InputError as e:
        raise InputError(f"{p.name}: {e}") from None
