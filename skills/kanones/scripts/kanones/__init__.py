"""Kanones: dates as scholars write them, read into year ranges with a stated reason."""

from __future__ import annotations

from .dates.periods import BUILT_IN, Period, Periods, load_periods
from .dates.read import COLUMNS, Dating, Reader, read, read_all
from .errors import InputError
from .measures.read import Measure, MeasureReader, read_measure, read_measures
from .settings import DEFAULT, Settings, load_settings, settings_from

__version__ = "0.1.0"

__all__ = [
    "BUILT_IN",
    "COLUMNS",
    "DEFAULT",
    "Dating",
    "InputError",
    "Measure",
    "MeasureReader",
    "Period",
    "Periods",
    "Reader",
    "Settings",
    "__version__",
    "load_periods",
    "load_settings",
    "read",
    "read_all",
    "read_measure",
    "read_measures",
    "settings_from",
]
