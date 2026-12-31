"""Bring the many ways of writing a measure to one canonical string.

As for dates, the steps run in a fixed order and the R package runs the same steps. The
canonical vocabulary: numbers (3, 1.5, 1/2), ``circa``, ``?``, `` - `` between the ends of a
range, unit names (multi-word names joined by ``_``), and standard names (``attic``, ...).
"""

from __future__ import annotations

import re
import unicodedata

_FRACTIONS = {
    "\u00bd": "1/2",
    "\u00bc": "1/4",
    "\u00be": "3/4",
    "\u2153": "1/3",
    "\u2154": "2/3",
    "\u215b": "1/8",
}
_WORDS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]

_STEPS: tuple[tuple[str, str], ...] = (
    (r"[\u2010\u2011\u2012\u2013\u2014\u2015\u2212]", "-"),
    (r"[()\[\]]", " "),
    (r"\?", " ? "),
    (r"(?<=\d),(?=\d{3}(?!\d))", ""),
    (r"\bm\.\s?p\.?(?=\s|$|,)", " mp "),
    (r"\b(?:circa|approximately|approx\.?|about|around|ca\.?|c\.|c(?=\s?\d))(?![a-z])\s*", " circa "),
    (r"\bhalf\s+(?:a|an)\b", " 1/2 "),
    (r"\b(?:a|an)\b", " 1 "),
    *((rf"\b{w}\b", f" {i} ") for i, w in enumerate(_WORDS, start=1)),
    (r"\b(?:of\s+)?(?:silver|gold|bronze|electrum)\b", " "),
    (r"\b(?:and|of|the)\b", " "),
    (r"\s+to\s+", " - "),
    (r"\s*-\s*", " - "),
    (r"[.,;:]+(?=\s|$)", " "),
    (r"\s+", " "),
)
_COMPILED = tuple((re.compile(p, re.ASCII), r) for p, r in _STEPS)
NUMBER_WORDS = re.compile(
    r"[\u00bc-\u00be\u2153\u2154\u215b]|\d/\d|\b(?:a|an|half|" + "|".join(_WORDS) + r")\b"
)


def normalise(text: str) -> str:
    """Return the canonical form of a measure expression."""
    s = text
    for char, fraction in _FRACTIONS.items():
        s = s.replace(char, f" {fraction} ")
    s = unicodedata.normalize("NFKC", s).lower()
    for pattern, replacement in _COMPILED:
        s = pattern.sub(replacement, s)
    return s.strip()


def uses_number_words(text: str) -> bool:
    """Whether the text writes a quantity as a fraction or in words (rule M02)."""
    return NUMBER_WORDS.search(text.lower()) is not None
