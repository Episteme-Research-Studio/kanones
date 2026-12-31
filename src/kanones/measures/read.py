"""Read a measure expression and give its modern range, its status and the reason.

It reads quantities and units, a compound or a range; settles the standard; computes the
modern range; decides the status; and writes the reason.

Every value is a range: the quantity times the unit's exact factor times the low and the
high modern value of its standard's base unit. Statuses are those of dates: read,
ambiguous (with every reading), unreadable (with the reason) and empty.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from ..settings import DEFAULT, Settings
from .normalise import normalise, uses_number_words
from .units import SYSTEM_WORDS, Standard, Unit, built_in_standards, built_in_units, load_standards

Status = Literal["read", "ambiguous", "unreadable", "empty"]
COLUMNS = (
    "status",
    "low",
    "high",
    "unit",
    "label",
    "system",
    "dimension",
    "approximate",
    "uncertain",
    "rules",
    "reason",
    "source",
    "readings",
)
SI = {"length": "m", "area": "m2", "volume": "l", "weight": "g"}
_MAIN = {"M01", "M02", "M03", "M04", "M08", "M09"}
_IONIC = (
    'the "Ionic" foot means different units in modern scholarship; '
    "name the standard: Attic, Doric, Samian or Olympic"
)


class Invalid(Exception):  # noqa: N818  (a verdict on the input)
    """A measure that cannot be read, with the reason."""


def fmt(x: float) -> str:
    """Four significant figures below 1000, whole numbers above; never an exponent."""
    if x == 0:
        return "0"
    if abs(x) >= 1000:
        return f"{x:.0f}"
    return f"{x:.{3 - math.floor(math.log10(abs(x)))}f}"


def label(low: float, high: float, dimension: str) -> str:
    """The range in words, in a unit that keeps the figures readable (km, ha, kg)."""
    unit, scale = {
        "length": ("m", 1.0),
        "area": ("m\u00b2", 1.0),
        "volume": ("l", 1.0),
        "weight": ("g", 1.0),
    }[dimension]
    if dimension == "length" and high >= 1000:
        unit, scale = "km", 1000.0
    elif dimension == "area" and high >= 10000:
        unit, scale = "ha", 10000.0
    elif dimension == "weight" and high >= 1000:
        unit, scale = "kg", 1000.0
    a, b = fmt(low / scale), fmt(high / scale)
    return f"{a} {unit}" if a == b else f"{a}\u2013{b} {unit}"


@dataclass(frozen=True)
class Reading:
    """One possible reading of a measure: a standard, a kind of measure and its range."""

    standard: Standard
    dimension: str
    low: float
    high: float

    @property
    def label(self) -> str:
        """The range in words."""
        return label(self.low, self.high, self.dimension)


@dataclass(frozen=True)
class Measure:
    """The reading of one measure expression."""

    text: str
    status: Status
    low: float | None = None
    high: float | None = None
    unit: str = ""
    system: str = ""
    dimension: str = ""
    approximate: bool = False
    uncertain: bool = False
    rules: tuple[str, ...] = ()
    reason: str = ""
    source: str = ""
    readings: tuple[Reading, ...] = ()

    @property
    def label(self) -> str:
        """The range in words, for a read measure; otherwise empty."""
        if self.status != "read" or self.low is None or self.high is None:
            return ""
        return label(self.low, self.high, self.dimension)

    @property
    def readings_label(self) -> str:
        """Every reading of an ambiguous measure, by standard (and kind, where they differ)."""
        kinds = len({r.dimension for r in self.readings}) > 1
        return " | ".join(
            f"{r.standard.name}{' ' + r.dimension if kinds else ''}: {r.label}" for r in self.readings
        )

    def as_row(self, prefix: str) -> dict[str, str]:
        """Return the result as text columns named ``<prefix>_status``, ``<prefix>_low``, ..."""
        values = {
            "status": self.status,
            "low": "" if self.low is None else f"{self.low:.6g}",
            "high": "" if self.high is None else f"{self.high:.6g}",
            "unit": self.unit,
            "label": self.label,
            "system": self.system,
            "dimension": self.dimension,
            "approximate": "true" if self.approximate else "false",
            "uncertain": "true" if self.uncertain else "false",
            "rules": " ".join(self.rules),
            "reason": self.reason,
            "source": self.source,
            "readings": self.readings_label,
        }
        return {f"{prefix}_{k}": values[k] for k in COLUMNS}

    def as_flat(self) -> dict[str, object]:
        """Return the result with the CSV columns as keys, numbers kept as numbers; for the service."""
        row = self.as_row("x")
        out: dict[str, object] = {"text": self.text}
        out.update({c: row[f"x_{c}"] for c in COLUMNS})
        out.update(
            {
                "low": _tidy(self.low),
                "high": _tidy(self.high),
                "approximate": self.approximate,
                "uncertain": self.uncertain,
            }
        )
        return out


def _tidy(x: float | None) -> float | None:
    """Round away the noise of binary floating point (529.1999999999999 becomes 529.2)."""
    return None if x is None else float(f"{x:.12g}")


_PLURAL = {"foot": "feet", "kotyle": "kotylai", "libra": "librae"}
"""Base units whose plural is not formed with -s (the rest take -s: drachms)."""


@dataclass(frozen=True)
class _Term:
    qty: float
    qty_text: str
    word: str
    units: tuple[Unit, ...]


def _number(token: str) -> float | None:
    if re.fullmatch(r"\d+(?:\.\d+)?", token, re.ASCII):
        return float(token)
    m = re.fullmatch(r"(\d+)/(\d+)", token, re.ASCII)
    if m is None:
        return None
    if float(m.group(2)) == 0:
        raise Invalid(f"{token} is not a quantity")
    return float(m.group(1)) / float(m.group(2))


class MeasureReader:
    """Reads measure expressions with one set of settings (and one table of standards)."""

    def __init__(self, settings: Settings = DEFAULT) -> None:
        self.settings = settings
        base = built_in_standards()
        self.standards = load_standards(settings.standards, base) if settings.standards else base
        self.by_name: dict[str, list[Unit]] = {}
        for u in built_in_units():
            for name in u.names:
                self.by_name.setdefault(name.replace(" ", "_"), []).append(u)
        names = sorted({n for n in self.by_name if "_" in n}, key=lambda n: (-len(n), n))
        self.joins = [(re.compile(rf"\b{re.escape(n.replace('_', ' '))}\b", re.ASCII), n) for n in names]

    # -- parsing ----------------------------------------------------------------------

    def _terms(self, tokens: list[str], systems: list[str]) -> list[_Term]:
        terms: list[list[object]] = []  # [qty, qty_text, word or None, units]
        for tok in tokens:
            if tok in SYSTEM_WORDS:
                systems.append(SYSTEM_WORDS[tok])
                continue
            if tok == "ionic":
                raise Invalid(_IONIC)
            n = _number(tok)
            if n is not None:
                last = terms[-1] if terms else None
                if (
                    last is not None
                    and last[2] is None
                    and "/" in tok
                    and "/" not in str(last[1])
                    and "." not in str(last[1])
                ):
                    last[0], last[1] = float(last[0]) + n, f"{last[1]} {tok}"  # type: ignore[arg-type]
                else:
                    terms.append([n, tok, None, ()])
                continue
            units = self.by_name.get(tok)
            if units is None:
                raise Invalid(f'no rule reads "{tok.replace("_", " ")}"')
            if not terms:
                terms.append([1.0, "1", None, ()])
            if terms[-1][2] is not None:
                raise Invalid("a quantity with two units")
            terms[-1][2], terms[-1][3] = tok, tuple(units)
        if not any(t[2] for t in terms):
            raise Invalid("no unit")
        if any(t[2] is None for t in terms):
            raise Invalid("a quantity without a unit")
        out = [_Term(float(t[0]), str(t[1]), str(t[2]), t[3]) for t in terms]  # type: ignore[arg-type]
        if any(t.qty == 0 for t in out):
            raise Invalid("a quantity of 0")
        return out

    # -- values -----------------------------------------------------------------------

    @staticmethod
    def _keys(terms: list[_Term]) -> set[tuple[str, str]]:
        sets = [{(u.dimension, s) for u in t.units for s in u.systems} for t in terms]
        return set.intersection(*sets)

    @staticmethod
    def _unit(t: _Term, key: tuple[str, str]) -> Unit:
        return next(u for u in t.units if u.dimension == key[0] and key[1] in u.systems)

    def _standard(self, u: Unit, key: tuple[str, str]) -> Standard:
        return self.standards[(key[1], "length" if u.of.startswith("foot") else key[0])]

    def _total(self, terms: list[_Term], key: tuple[str, str], which: str) -> float:
        total = 0.0
        for t in terms:
            total += t.qty * self._unit(t, key).factor_value
        u = self._unit(terms[0], key)
        b = float(getattr(self._standard(u, key), which))
        k = u.power
        bk = b if k == 1 else b * b if k == 2 else b * b * b
        return total * bk * (1000.0 if k == 3 else 1.0)

    def _reading(
        self, left: list[_Term], right: list[_Term] | None, key: tuple[str, str], circa: bool
    ) -> Reading:
        u = self._unit(left[0], key)
        std = self._standard(u, key)
        low = self._total(left, key, "low")
        high = self._total(right or left, key, "high")
        if right is not None and self._total(right, key, "low") < low:
            raise Invalid("the range runs backwards")
        if circa:
            p = self.settings.circa_percent
            low, high = low * (1 - p / 100), high * (1 + p / 100)
        return Reading(std, key[0], low, high)

    # -- the whole --------------------------------------------------------------------

    def read(self, text: str) -> Measure:
        """Read one measure expression."""
        s = normalise(text)
        if not s:
            return Measure(text, "empty")
        try:
            return self._read(text, s)
        except Invalid as e:
            return Measure(text, "unreadable", rules=("M12",), reason=f"Unreadable (M12): {e}.")

    def _read(self, text: str, s: str) -> Measure:
        for pattern, joined in self.joins:
            s = pattern.sub(joined, s)
        tokens = s.split(" ")
        uncertain, circa = "?" in tokens, "circa" in tokens
        tokens = [t for t in tokens if t not in ("?", "circa")]
        systems: list[str] = []
        left, right, number_range = self._sides(tokens, systems)
        named = self._named(systems)
        readings = self._readings(left, right, named, number_range, circa)
        rules = self._rules(text, left, right, named)
        tail: list[str] = []
        if len(readings) > 1 and not named:
            readings, tail = self._default(readings, tail)
        if len(readings) > 1:
            return self._ambiguous(text, readings)
        r = readings[0]
        if not named:
            rules.add("M10")
            if not tail:
                tail.append(
                    f"no standard named, and only the {r.standard.name} standard has these units (M10)"
                )
        if circa:
            rules.add("M06")
            p = self.settings.circa_percent
            tail.append(f'"c." widens it by {p}% each way (M06; circa_percent = {p})')
        if uncertain:
            rules.add("M07")
            tail.append('"?" marks it uncertain (M07)')
        body = self._body(left, right, (r.dimension, r.standard.system), number_range)
        main = ", ".join(sorted(rules & _MAIN))
        std = r.standard
        value = f"{std.base} = {std.low}\u2013{std.high} {std.unit}"
        reason = f"{r.label}: {body} on the {std.name} standard, {value} ({main})" + "".join(
            f"; {x}" for x in tail
        )
        return Measure(
            text,
            "read",
            r.low,
            r.high,
            SI[r.dimension],
            std.system,
            r.dimension,
            approximate=circa,
            uncertain=uncertain,
            rules=tuple(sorted(rules)),
            reason=reason + ".",
            source=std.source,
        )

    def _sides(self, tokens: list[str], systems: list[str]) -> tuple[list[_Term], list[_Term] | None, bool]:
        """Split a range at its dash; a bare number before the dash takes the unit after it."""
        if "-" not in tokens:
            return self._terms(tokens, systems), None, False
        if tokens.count("-") > 1:
            raise Invalid("more than one range dash")
        i = tokens.index("-")
        right = self._terms(tokens[i + 1 :], systems)
        lt = tokens[:i]
        if lt and all(_number(t) is not None for t in lt) and len(right) == 1:
            q = 0.0
            for t in lt:
                q += _number(t) or 0.0
            return [_Term(q, " ".join(lt), right[0].word, right[0].units)], right, True
        return self._terms(lt, systems), right, False

    def _named(self, systems: list[str]) -> list[str]:
        named = sorted(set(systems))
        if len(named) > 1:
            names = [self.standards[k].name for k in self.standards if k[0] in named]
            shown = sorted({n.split(" ")[0] for n in names})
            raise Invalid(f"it names two standards: {' and '.join(shown)}")
        return named

    def _readings(
        self, left: list[_Term], right: list[_Term] | None, named: list[str], number_range: bool, circa: bool
    ) -> list[Reading]:
        """Every standard that has all the units (or the one named), each as a reading."""
        keys = self._keys(left + (right or []))
        if named:
            keys = {k for k in keys if k[1] == named[0]}
            if not keys:
                name = next(v.name for k, v in self.standards.items() if k[0] == named[0])
                if len(left + (right or [])) == 1 or number_range:
                    raise Invalid(f"the {name} standard has no unit {left[0].word.replace('_', ' ')}")
                raise Invalid(f"the {name} standard does not have all of these units")
        elif not keys:
            raise Invalid("no single standard has all of these units")
        readings: list[Reading] = []
        problem: Invalid | None = None
        for key in keys:
            try:
                readings.append(self._reading(left, right, key, circa))
            except Invalid as e:
                problem = e
        if not readings and problem is not None:
            raise problem
        readings.sort(key=lambda r: (r.standard.name, r.dimension))
        return readings

    @staticmethod
    def _rules(text: str, left: list[_Term], right: list[_Term] | None, named: list[str]) -> set[str]:
        flags = {
            "M02": uses_number_words(text),
            "M03": bool(named),
            "M04": len(left) > 1 or (right is not None and len(right) > 1),
            "M05": right is not None,
            "M08": any(u.power > 1 for t in left for u in t.units),
        }
        return {"M01", "M09"} | {rule for rule, on in flags.items() if on}

    @staticmethod
    def _ambiguous(text: str, readings: list[Reading]) -> Measure:
        kinds = {r.dimension for r in readings}
        shown = Measure(text, "ambiguous", readings=tuple(readings)).readings_label
        if len(kinds) > 1:
            why = f"Ambiguous (M11): the same word names more than one kind of measure; it reads as {shown}."
            return Measure(text, "ambiguous", rules=("M11",), reason=why, readings=tuple(readings))
        kind = kinds.pop()
        setting = "length_system" if kind in ("length", "area") else f"{kind}_system"
        why = (
            f"Ambiguous (M10): no standard named, and it reads as {shown}; "
            f"name the standard, or set {setting}."
        )
        return Measure(text, "ambiguous", rules=("M10",), reason=why, readings=tuple(readings))

    def _default(self, readings: list[Reading], tail: list[str]) -> tuple[list[Reading], list[str]]:
        s = self.settings
        chosen = {
            "length": s.length_system,
            "area": s.length_system,
            "volume": s.volume_system,
            "weight": s.weight_system,
        }
        kept = [r for r in readings if chosen[r.dimension] == r.standard.system]
        if len(kept) != 1:
            return readings, tail
        r = kept[0]
        setting = "length_system" if r.dimension in ("length", "area") else f"{r.dimension}_system"
        return kept, [f"no standard named, read as {r.standard.name} (M10; {setting} = {r.standard.system})"]

    def _body(
        self, left: list[_Term], right: list[_Term] | None, key: tuple[str, str], number_range: bool
    ) -> str:
        def desc(t: _Term) -> str:
            u = self._unit(t, key)
            word = "foot" if u.of.startswith("foot") else self._standard(u, key).base
            if u.factor_value > 1:
                word = _PLURAL.get(word, word + "s")
            base = {1: "", 2: "square ", 3: "cubic "}[u.power] + word
            return f"{t.qty_text} \u00d7 {u.unit} ({u.factor} {base} each)"

        if right is None:
            return " + ".join(desc(t) for t in left)
        if number_range:
            return f"a range (M05) from {left[0].qty_text} to {desc(right[0])}"
        return (
            f"a range (M05) from {' + '.join(desc(t) for t in left)} to {' + '.join(desc(t) for t in right)}"
        )


@lru_cache(maxsize=16)
def measure_reader(settings: Settings = DEFAULT) -> MeasureReader:
    """Return a measure reader for these settings, made once and reused."""
    return MeasureReader(settings)


def read_measure(text: str, settings: Settings = DEFAULT) -> Measure:
    """Read one measure expression, as scholars write it, into a modern range with a reason."""
    return measure_reader(settings).read(text)


def read_measures(texts: list[str], settings: Settings = DEFAULT) -> list[Measure]:
    """Read many measure expressions with the same settings."""
    r = measure_reader(settings)
    return [r.read(t) for t in texts]
