"""The rules that read one end of a date.

One end is a year, a decade, a century or part of one, a split year, an Olympiad or a
named period.

Each rule is one function that takes the canonical text of a piece (see ``normalise``)
and returns an ``Atom`` or None. An atom knows its rules, a phrase for the reason, and
how to compute its years for a given era: the era is often settled only later, from the
other end of a range or from the settings. A rule that recognises a piece but finds it
impossible (366/7 BC, Olympiad 100 year 5) raises ``Invalid`` with the reason.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from ..settings import Era, Settings
from .periods import Periods
from .years import add, from_astronomical

Bounds = tuple[int, int]


class Invalid(Exception):  # noqa: N818  (it is a verdict on the input, not a program error)
    """A piece that a rule recognises but that cannot be a date, with the reason."""


@dataclass(frozen=True)
class Atom:
    """One end of a date, read by one or more rules."""

    kind: str
    era: Era | None
    needs_era: bool
    rules: tuple[str, ...]
    phrase: str
    compute: Callable[[Era | None], Bounds]
    approximate: bool = False
    widened: bool = False
    uncertain: bool = False
    digits: str = ""

    def bounds(self, era: Era | None) -> Bounds:
        """Return (start, end) in historical years, for the given era if the atom needs one."""
        return self.compute(era)


def phrase(description: str, rules: tuple[str, ...], note: str = "") -> str:
    """Return 'description (T01, T03; note)'."""
    return f"{description} ({', '.join(rules)}{'; ' + note if note else ''})"


def year_bounds(year: int, era: Era | None) -> Bounds:
    """Return the bounds of a year written without a sign, in an era."""
    if year == 0:
        raise Invalid("there is no year 0: 1 BC is followed by AD 1")
    y = -year if era == "BC" else year
    return (y, y)


def _circa(bounds: Bounds, n: int) -> Bounds:
    return (add(bounds[0], -n), add(bounds[1], n))


def _signed(digits: str, s: Settings) -> int:
    if s.signed_numbers == "astronomical":
        return from_astronomical(-int(digits))
    if int(digits) == 0:
        raise Invalid("there is no year 0 in historical numbering (signed_numbers = historical)")
    return -int(digits)


# ------------------------------------------------------------------------------- years


def read_year(rest: str, era: Era | None, s: Settings) -> Atom | None:
    """T01 a year, T02 a signed number, T03 either with "c."."""
    m = re.fullmatch(r"(circa )?(-)?(\d+)", rest, re.ASCII)
    if m is None:
        return None
    circa, minus, digits = m.group(1) is not None, m.group(2) is not None, m.group(3)
    n = s.circa_years
    if minus:
        if era is not None:
            raise Invalid("a signed number takes no era: write -350 or 350 BC")
        year = _signed(digits, s)
        note = f"signed_numbers = {s.signed_numbers}"
        if circa:
            rules = ("T02", "T03")
            desc = f'a signed number with "c.", {n} years each way'
            return Atom(
                "signed",
                None,
                False,
                rules,
                phrase(desc, rules, f"{note}; circa_years = {n}"),
                lambda _e: _circa((year, year), n),
                approximate=True,
                widened=True,
            )
        desc = f"a signed number in {s.signed_numbers} numbering"
        return Atom("signed", None, False, ("T02",), phrase(desc, ("T02",), note), lambda _e: (year, year))
    y = int(digits)
    if circa:
        rules = ("T01", "T03")
        desc = f'a year with "c.", {n} years each way'
        return Atom(
            "circa",
            era,
            True,
            rules,
            phrase(desc, rules, f"circa_years = {n}"),
            lambda e: _circa(year_bounds(y, e), n),
            approximate=True,
            widened=True,
        )
    return Atom(
        "year", era, True, ("T01",), phrase("a year", ("T01",)), lambda e: year_bounds(y, e), digits=digits
    )


# ------------------------------------------------------------------------------- decades


def read_decade(rest: str, era: Era | None, s: Settings) -> Atom | None:
    """T05 a decade: 350s BC is 359-350 BC; AD 350s is AD 350-359; 0s AD is AD 1-9."""
    m = re.fullmatch(r"decade (\d*0)", rest, re.ASCII)
    if m is None:
        return None
    d = int(m.group(1))

    def compute(e: Era | None) -> Bounds:
        if e == "BC":
            return (-(d + 9), -d) if d else (-9, -1)
        return (d, d + 9) if d else (1, 9)

    return Atom("decade", era, True, ("T05",), phrase("a decade", ("T05",)), compute)


# ------------------------------------------------------------------------------- split years


def read_split(rest: str, era: Era | None, s: Settings) -> Atom | None:
    """T12 a split year: 366/5 BC is one civic year running from 366 into 365 BC."""
    m = re.fullmatch(r"(\d+)/(\d+)", rest, re.ASCII)
    if m is None:
        return None
    a, b = m.group(1), m.group(2)
    first = int(a)
    second = int(a[: len(a) - len(b)] + b) if len(b) < len(a) else int(b)

    def compute(e: Era | None) -> Bounds:
        if e == "BC" and second == first - 1:
            return (-first, -second)
        if e == "AD" and second == first + 1:
            return (first, second)
        raise Invalid(f"{a}/{b} {e} is not a split year: the second year must be the year after the first")

    if s.split_year == "attic":
        desc = "an Attic civic year, midsummer to midsummer"
        return Atom("split", era, True, ("T12",), phrase(desc, ("T12",), "split_year = attic"), compute)
    return Atom(
        "split",
        era,
        True,
        ("T12",),
        phrase("one of two consecutive years", ("T12",), "split_year = none"),
        compute,
        uncertain=True,
    )


# ------------------------------------------------------------------------------- centuries

_THIRDS = {
    "early": (0, 34, "the early third"),
    "mid": (34, 67, "the middle third"),
    "late": (67, 100, "the late third"),
}
_QUARTERS = {
    "early": (0, 25, 'the first quarter, as "early",'),
    "mid": (25, 75, 'the middle half, as "mid",'),
    "late": (75, 100, 'the last quarter, as "late",'),
}
_ORDINAL = {1: "first", 2: "second", 3: "third", 4: "fourth"}


def _part(word: str | None, s: Settings) -> tuple[int, int, str, tuple[str, ...], str]:
    """Return (from offset, to offset, description, rules, note) for a part of a century."""
    if word is None:
        return (0, 100, "a century", ("T06",), "")
    if word in _THIRDS or word in _QUARTERS:
        a, b, d = (_THIRDS if s.parts == "thirds" else _QUARTERS)[word]
        return (a, b, f"{d} of a century", ("T06", "T07"), f"parts = {s.parts}")
    kind, n = word.split()
    if kind == "half":
        i = int(n)
        return (50 * (i - 1), 50 * i, f"the {_ORDINAL[i]} half of a century", ("T06", "T08"), "")
    i = int(n)
    return (25 * (i - 1), 25 * i, f"the {_ORDINAL[i]} quarter of a century", ("T06", "T09"), "")


def read_century(rest: str, era: Era | None, s: Settings) -> Atom | None:
    """T06 a century; T07 its early, middle or late part; T08 a half; T09 a quarter."""
    m = re.fullmatch(r"(circa )?(?:(early|mid|late|half [12]|quarter [1-4]) )?century (\d+)", rest, re.ASCII)
    if m is None:
        return None
    circa, n = m.group(1) is not None, int(m.group(3))
    a, b, desc, rules, note = _part(m.group(2), s)
    if circa:
        rules = tuple(sorted({*rules, "T03"}))
        desc += ', marked approximate by "c."'

    def compute(e: Era | None) -> Bounds:
        if n == 0:
            raise Invalid("there is no century 0: the 1st century BC is followed by the 1st century AD")
        first = -100 * n if e == "BC" else 100 * (n - 1) + 1
        return (add(first, a), add(first, b - 1))

    return Atom("century", era, True, rules, phrase(desc, rules, note), compute, approximate=circa)


# ------------------------------------------------------------------------------- Olympiads


def read_olympiad(rest: str, era: Era | None, s: Settings) -> Atom | None:
    """T13 an Olympiad, or one year of it: Ol. 1.1 = 776/5 BC; each Olympiad spans four years."""
    m = re.fullmatch(r"olympiad (\d+)(?:\.(\d+))?", rest, re.ASCII)
    if m is None:
        return None
    if era is not None:
        raise Invalid("an Olympiad date takes no era")
    n, k = int(m.group(1)), int(m.group(2)) if m.group(2) else None
    if n < 1:
        raise Invalid("Olympiads are numbered from Olympiad 1 (776/5 BC)")
    if k is not None and not 1 <= k <= 4:
        raise Invalid(f"an Olympiad year is year 1 to 4, not {k}")
    first = -775 + 4 * (n - 1) + ((k or 1) - 1)  # astronomical
    last = first + (1 if k else 4)
    desc = f"Olympiad {n}, year {k}" if k else f"the four years of Olympiad {n}"
    bounds = (from_astronomical(first), from_astronomical(last))
    return Atom(
        "olympiad", None, False, ("T13",), phrase(desc, ("T13",), "Ol. 1.1 = 776/5 BC"), lambda _e: bounds
    )


# ------------------------------------------------------------------------------- periods


def read_period(rest: str, era: Era | None, periods: Periods) -> Atom | None:
    """T14 a named period, from the chosen table."""
    if re.search(r"\d", rest, re.ASCII):
        return None
    p = periods.find(rest)
    if p is None:
        return None
    if era is not None:
        raise Invalid("a named period takes no era")
    desc = f"the period {p.name} as defined in {p.source}"
    return Atom("period", None, False, ("T14",), phrase(desc, ("T14",)), lambda _e: (p.start, p.end))


# ------------------------------------------------------------------------------- one end

_ERAS: dict[str, Era] = {"bc": "BC", "ad": "AD"}
_RULES = (read_year, read_decade, read_split, read_century, read_olympiad)


def read_atom(piece: str, s: Settings, periods: Periods) -> Atom | None:
    """Read one end of a date: the era words are taken out, then each rule is tried in turn."""
    words = piece.split(" ")
    eras = {_ERAS[w] for w in words if w in _ERAS}
    if len(eras) > 1:
        raise Invalid("it has both BC and AD")
    era = eras.pop() if eras else None
    rest = " ".join(w for w in words if w not in _ERAS)
    for rule in _RULES:
        atom = rule(rest, era, s)
        if atom is not None:
            return atom
    return read_period(rest, era, periods)
