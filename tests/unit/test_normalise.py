"""Normalisation: the many spellings of one expression become one canonical string."""

from __future__ import annotations

import pytest

from kanones.dates.normalise import normalise


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        # eras
        ("350 BC", "350 bc"),
        ("350 B.C.", "350 bc"),
        ("350 BCE", "350 bc"),
        ("350 b.c.e.", "350 bc"),
        ("AD 14", "ad 14"),
        ("A.D. 14", "ad 14"),
        ("14 CE", "14 ad"),
        ("14 C.E.", "14 ad"),
        # circa
        ("c. 350 BC", "circa 350 bc"),
        ("c.350 BC", "circa 350 bc"),
        ("ca. 350 BC", "circa 350 bc"),
        ("Circa 350 BC", "circa 350 bc"),
        ("about 350 BC", "circa 350 bc"),
        # centuries and their parts
        ("4th c. BC", "century 4 bc"),
        ("4th c BC", "century 4 bc"),
        ("4th cent. BC", "century 4 bc"),
        ("fourth century BC", "century 4 bc"),
        ("1st century AD", "century 1 ad"),
        ("early 4th c. BC", "early century 4 bc"),
        ("mid-4th century BC", "mid century 4 bc"),
        ("middle of the 4th century BC", "mid century 4 bc"),
        ("Late 5th c. BC", "late century 5 bc"),
        ("first half of the 4th c. BC", "half 1 century 4 bc"),
        ("2nd half of the 4th century BC", "half 2 century 4 bc"),
        ("3rd quarter of the 4th c. BC", "quarter 3 century 4 bc"),
        ("last quarter of the 5th c. BC", "quarter 4 century 5 bc"),
        ("c. 4th century BC", "circa century 4 bc"),
        # ranges
        ("400–350 BC", "400 - 350 bc"),
        ("400 — 350 BC", "400 - 350 bc"),
        ("400 to 350 BC", "400 - 350 bc"),
        ("4th–3rd c. BC", "century 4 - century 3 bc"),
        ("late 5th–early 4th c. BC", "late century 5 - early century 4 bc"),
        ("27 BC–AD 14", "27 bc - ad 14"),
        ("−350", "-350"),
        ("-400 - -350", "-400 - -350"),
        ("c. -350", "circa -350"),
        ("after -350", "after -350"),
        ("before −350", "before -350"),
        # open ranges
        ("after 366 BC", "after 366 bc"),
        ("post 366 BC", "after 366 bc"),
        ("not before 366 BC", "after 366 bc"),
        ("t.p.q. 366 BC", "after 366 bc"),
        ("terminus post quem 366 BC", "after 366 bc"),
        ("before 323 BC", "before 323 bc"),
        ("ante 323 BC", "before 323 bc"),
        ("not after 323 BC", "before 323 bc"),
        ("t.a.q. 323 BC", "before 323 bc"),
        # decades, split years, Olympiads
        ("350s BC", "decade 350 bc"),
        ("the 350s BC", "decade 350 bc"),
        ("366/5 BC", "366/5 bc"),
        ("366 / 365 BC", "366/365 bc"),
        ("Ol. 100.1", "olympiad 100.1"),
        ("Olympiad 100", "olympiad 100"),
        ("ol 100", "olympiad 100"),
        # uncertainty and noise
        ("350 BC?", "350 bc ?"),
        ("(4th c. BC)", "century 4 bc"),
        ("  4th   c.  BC. ", "century 4 bc"),
        ("Hellenistic", "hellenistic"),
        ("Late Classical", "late classical"),
        ("", ""),
    ],
)
def test_normalise(text: str, canonical: str) -> None:
    assert normalise(text) == canonical
