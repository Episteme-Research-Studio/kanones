"""Read a whole date expression.

An expression is one end, a range of two, or an open range. Reading it settles the era,
decides the status and writes the reason.

Statuses:
    read        one reading, with its years
    ambiguous   more than one reading (usually a missing era); the readings are listed
    unreadable  no rule reads it, or a rule finds it impossible; the reason says which
    empty       nothing written
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from .grammar import Atom, Bounds, Invalid, read_atom, year_bounds
from .normalise import normalise
from .periods import BUILT_IN, Periods, load_periods
from .settings import DEFAULT, Era, Settings
from .years import add, edtf_range, label_range

Status = Literal["read", "ambiguous", "unreadable", "empty"]
Range = tuple[int | None, int | None]
LIMIT = 9999
COLUMNS = (
    "status",
    "start",
    "end",
    "label",
    "edtf",
    "approximate",
    "uncertain",
    "rules",
    "reason",
    "readings",
)


@dataclass(frozen=True)
class Dating:
    """The reading of one date expression."""

    text: str
    status: Status
    start: int | None = None
    end: int | None = None
    approximate: bool = False
    uncertain: bool = False
    rules: tuple[str, ...] = ()
    reason: str = ""
    readings: tuple[Range, ...] = ()
    widened: bool = False

    @property
    def label(self) -> str:
        """The range in words, for a read date; otherwise empty."""
        return label_range(self.start, self.end) if self.status == "read" else ""

    @property
    def edtf(self) -> str:
        """The EDTF Level 1 form, for a read date; otherwise empty."""
        if self.status != "read":
            return ""
        return edtf_range(
            self.start, self.end, uncertain=self.uncertain, approximate=self.approximate and not self.widened
        )

    def as_row(self, prefix: str) -> dict[str, str]:
        """Return the result as text columns named ``<prefix>_status``, ``<prefix>_start``, ..."""
        values = {
            "status": self.status,
            "start": "" if self.start is None else str(self.start),
            "end": "" if self.end is None else str(self.end),
            "label": self.label,
            "edtf": self.edtf,
            "approximate": "true" if self.approximate else "false",
            "uncertain": "true" if self.uncertain else "false",
            "rules": " ".join(self.rules),
            "reason": self.reason,
            "readings": " | ".join(label_range(a, b) for a, b in self.readings),
        }
        return {f"{prefix}_{k}": values[k] for k in COLUMNS}

    def as_flat(self) -> dict[str, object]:
        """Return the result with the CSV columns as keys, numbers kept as numbers; for the service."""
        row = self.as_row("x")
        return {
            "text": self.text,
            "status": self.status,
            "start": self.start,
            "end": self.end,
            "label": self.label,
            "edtf": self.edtf,
            "approximate": self.approximate,
            "uncertain": self.uncertain,
            "rules": row["x_rules"],
            "reason": self.reason,
            "readings": row["x_readings"],
        }

    def as_dict(self) -> dict[str, object]:
        """Return the result as plain data, for JSON."""
        return {
            "text": self.text,
            "status": self.status,
            "start": self.start,
            "end": self.end,
            "label": self.label,
            "edtf": self.edtf,
            "approximate": self.approximate,
            "uncertain": self.uncertain,
            "rules": list(self.rules),
            "reason": self.reason,
            "readings": [{"start": a, "end": b, "label": label_range(a, b)} for a, b in self.readings],
        }


@dataclass(frozen=True)
class _Expression:
    kind: Literal["single", "range", "after", "before"]
    atoms: tuple[Atom, ...]
    short: bool = False


def _split_ranges(s: str) -> list[tuple[str, str]]:
    """Every way of cutting the text at a range dash."""
    return [(s[: m.start()], s[m.end() :]) for m in re.finditer(" - ", s)]


class Reader:
    """Reads date expressions with one set of settings (and its period table)."""

    def __init__(self, settings: Settings = DEFAULT) -> None:
        self.settings = settings
        self.periods = load_periods(settings.periods) if settings.periods else Periods(BUILT_IN)

    # -- parsing ---------------------------------------------------------------------

    def _atom(self, piece: str) -> Atom | None:
        return read_atom(piece, self.settings, self.periods)

    def _expression(self, s: str) -> _Expression | None:
        m = re.fullmatch(r"(after|before) (.+)", s)
        if m:
            atom = self._atom(m.group(2))
            return None if atom is None else _Expression(m.group(1), (atom,))  # type: ignore[arg-type]
        problem: Invalid | None = None
        for left, right in _split_ranges(s):
            try:
                la, ra = self._atom(left), self._atom(right)
            except Invalid as e:
                problem = problem or e
                continue
            if la is not None and ra is not None:
                short = la.kind == ra.kind == "year" and len(ra.digits) < len(la.digits)
                return _Expression("range", (la, ra), short)
        atom = self._atom(s)
        if atom is None and problem is not None:
            raise problem
        return None if atom is None else _Expression("single", (atom,))

    # -- years -----------------------------------------------------------------------

    def _bounds(self, x: _Expression, era: Era | None) -> tuple[Range, list[Bounds]]:
        """Return the date's range and each atom's own bounds, within the limits Terminus reads."""
        rng, parts = self._raw_bounds(x, era)
        if any(abs(y) > LIMIT for b in parts for y in b):
            raise Invalid(f"Terminus reads years from {LIMIT} BC to AD {LIMIT}")
        return rng, parts

    def _raw_bounds(self, x: _Expression, era: Era | None) -> tuple[Range, list[Bounds]]:
        """Return the date's range and each atom's own bounds, for an era where one is missing."""
        if x.kind == "range":
            la, ra = x.atoms
            le, re_ = la.era or ra.era or era, ra.era or la.era or era
            lb = la.bounds(le)
            if x.short:
                rb = year_bounds(int(la.digits[: len(la.digits) - len(ra.digits)] + ra.digits), re_)
            else:
                rb = ra.bounds(re_)
            if rb[1] < lb[0]:
                raise Invalid(f"the range ends before it starts: {label_range(*lb)} to {label_range(*rb)}")
            return (lb[0], rb[1]), [lb, rb]
        a = x.atoms[0]
        b = a.bounds(a.era or era)
        inclusive = self.settings.open_inclusive
        if x.kind == "after":
            return (b[1] if inclusive else add(b[1], 1), None), [b]
        if x.kind == "before":
            return (None, b[0] if inclusive else add(b[0], -1)), [b]
        return (b[0], b[1]), [b]

    def _needs_era(self, x: _Expression) -> bool:
        if x.kind == "range":
            written = any(a.era for a in x.atoms)
            return not written and any(a.needs_era for a in x.atoms)
        a = x.atoms[0]
        return a.needs_era and a.era is None

    # -- reasons ---------------------------------------------------------------------

    def _reason(self, x: _Expression, rng: Range, parts: list[Bounds], tail: list[str]) -> str:
        label = label_range(*rng)
        if x.kind == "range":
            (la, ra), (lb, rb) = x.atoms, parts
            body = f"a range (T10) from {la.phrase}, {label_range(*lb)}, to {ra.phrase}, {label_range(*rb)}"
            if x.short:
                body += ", the second year written short"
        elif x.kind in ("after", "before"):
            flag = "true" if self.settings.open_inclusive else "false"
            body = (
                f"an open range (T11; open_inclusive = {flag}) {x.kind} "
                f"{x.atoms[0].phrase}, {label_range(*parts[0])}"
            )
        else:
            body = x.atoms[0].phrase
        return f"{label}: " + "; ".join([body, *tail]) + "."

    # -- the whole -------------------------------------------------------------------

    def read(self, text: str) -> Dating:
        """Read one date expression."""
        s = normalise(text)
        if not s:
            return Dating(text, "empty")
        marked = "?" in s.split(" ")
        s = " ".join(w for w in s.split(" ") if w != "?")
        try:
            x = self._expression(s)
            if x is None:
                return Dating(
                    text,
                    "unreadable",
                    rules=("T16",),
                    reason=f'Unreadable (T16): no rule reads "{text.strip()}".',
                )
            return self._settle(text, x, marked)
        except Invalid as e:
            return Dating(text, "unreadable", rules=("T16",), reason=f"Unreadable (T16): {e}.")

    def _settle(self, text: str, x: _Expression, marked: bool) -> Dating:
        tail: list[str] = []
        extra: set[str] = (
            {"T10"} if x.kind == "range" else {"T11"} if x.kind in ("after", "before") else set()
        )
        era: Era | None = None
        if self._needs_era(x):
            if self.settings.default_era:
                era = self.settings.default_era
                tail.append(f"no era given, read as {era} (T15; default_era = {era})")
            else:
                found: list[tuple[Era, Range, list[Bounds]]] = []
                problem: Invalid | None = None
                for e in ("BC", "AD"):
                    try:
                        found.append((e, *self._bounds(x, e)))
                    except Invalid as err:
                        problem = problem or err
                if not found and problem is not None:
                    raise problem
                if len(found) > 1:
                    readings = tuple(r for _e, r, _p in found)
                    both = " or ".join(label_range(*r) for r in readings)
                    return Dating(
                        text,
                        "ambiguous",
                        rules=("T15",),
                        readings=readings,
                        reason=f"Ambiguous (T15): no era given; it reads as {both}. "
                        "Add the era, or set default_era.",
                    )
                era = found[0][0]
                tail.append(f"no era given, and only {era} fits (T15)")
            extra.add("T15")
        rng, parts = self._bounds(x, era)
        uncertain = marked or any(a.uncertain for a in x.atoms)
        if marked:
            tail.append('"?" marks it uncertain (T04)')
            extra.add("T04")
        rules = tuple(sorted({r for a in x.atoms for r in a.rules} | extra))
        return Dating(
            text,
            "read",
            rng[0],
            rng[1],
            approximate=any(a.approximate for a in x.atoms),
            uncertain=uncertain,
            rules=rules,
            reason=self._reason(x, rng, parts, tail),
            widened=any(a.widened for a in x.atoms),
        )


@lru_cache(maxsize=16)
def reader(settings: Settings = DEFAULT) -> Reader:
    """Return a reader for these settings, made once and reused."""
    return Reader(settings)


def read(text: str, settings: Settings = DEFAULT) -> Dating:
    """Read one date expression, as scholars write it, into a range of years with a reason."""
    return reader(settings).read(text)


def read_all(texts: list[str], settings: Settings = DEFAULT) -> list[Dating]:
    """Read many date expressions with the same settings."""
    r = reader(settings)
    return [r.read(t) for t in texts]
