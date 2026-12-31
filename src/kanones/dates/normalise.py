"""Bring the many ways of writing a date to one canonical string.

The steps run in a fixed order, and the R package runs the same steps in the same
order. Each step is one regular expression, so that the two can be compared line by
line. The canonical vocabulary is small: ``bc``, ``ad``, ``circa``, ``century N``,
``early``, ``mid``, ``late``, ``half N``, ``quarter N``, ``decade N``, ``after``,
``before``, ``olympiad N.k``, ``A/B``, `` - `` between the ends of a range, and ``?``.
"""

from __future__ import annotations

import re
import unicodedata

_NUMBER_WORDS = (
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "ninth",
    "tenth",
    "eleventh",
    "twelfth",
    "thirteenth",
    "fourteenth",
    "fifteenth",
    "sixteenth",
    "seventeenth",
    "eighteenth",
    "nineteenth",
    "twentieth",
)

_LETTER = "(?![a-z])"

# (pattern, replacement) in order. Spaces are generous; the last step collapses them.
_STEPS: tuple[tuple[str, str], ...] = (
    (r"[\u2010\u2011\u2012\u2013\u2014\u2015\u2212]", "-"),
    (r"[()\[\]]", " "),
    (r"\?", " ? "),
    # eras
    (rf"\bb\.?\s?c\.?\s?e\.?{_LETTER}", " bc "),
    (rf"\bb\.?\s?c\.?{_LETTER}", " bc "),
    (rf"\ba\.?\s?d\.?{_LETTER}", " ad "),
    (rf"(?<=[\d ])c\.?\s?e\.?{_LETTER}", " ad "),
    # open ranges
    (r"\bnot before\b", " after "),
    (r"\bnot after\b", " before "),
    (rf"\b(?:terminus post quem|t\.?\s?p\.?\s?q\.?|later than|post|after){_LETTER}", " after "),
    (rf"\b(?:terminus ante quem|t\.?\s?a\.?\s?q\.?|earlier than|ante|before){_LETTER}", " before "),
    # Olympiads
    (r"\bol(?:ympiad)?\.?\s*(\d+)", r" olympiad \1"),
    # ordinals: number words, then suffixes
    *((rf"\b{w}\b", f" {i}th ") for i, w in enumerate(_NUMBER_WORDS, start=1)),
    (r"\b(\d+)\s?(?:st|nd|rd|th)\b", r"\1th"),
    # halves and quarters
    (r"\b(?:latter|last)\s+half\b", " half 2 "),
    (r"\blast\s+quarter\b", " quarter 4 "),
    (r"\b([12])th\s+half\b", r" half \1 "),
    (r"\b([1-4])th\s+quarter\b", r" quarter \1 "),
    # centuries; a bare ordinal in a range of centuries ("4th-3rd c.") is a century too
    (rf"\b(\d+)th\s*(?:centuries|century|cent\.?|c\.|c){_LETTER}", r" century \1 "),
    (r"\b(\d+)th\b(?=.*\bcentury\b)", r" century \1 "),
    # parts of a century
    (r"\bmiddle\b", " mid "),
    (r"\bmid-", " mid "),
    (r"\b(?:of|the)\b", " "),
    # circa
    (rf"\b(?:circa|approximately|approx\.?|about|around|ca\.?|c\.|c(?=\s?-?\d)){_LETTER}?", " circa "),
    # decades
    (r"\b(\d*0)\s?'?s\b", r" decade \1 "),
    # ranges and signs
    (r"\s+to\s+", " - "),
    (r"\s*-\s*", " - "),
    (r"^\s*-\s*(?=\d)", "-"),
    (r" -\s+-\s+(?=\d)", " - -"),
    (r"\b(circa|after|before) - (?=\d)", r"\1 -"),
    (r"(\d+)\s*/\s*(\d+)", r"\1/\2"),
    # leftovers
    (r"[.,;:]+(?=\s|$)", " "),
    (r"\s+", " "),
)

_COMPILED = tuple((re.compile(p, re.ASCII), r) for p, r in _STEPS)  # ASCII: as PCRE in R


def normalise(text: str) -> str:
    """Return the canonical form of a date expression (lower case, one spelling per word)."""
    s = unicodedata.normalize("NFKC", text).lower()
    for pattern, replacement in _COMPILED:
        s = pattern.sub(replacement, s)
    return s.strip()
