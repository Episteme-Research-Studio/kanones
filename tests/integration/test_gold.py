"""The gold set: expected readings worked out independently of the package (tests/data/make_gold.py)."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from terminus import read

GOLD = Path(__file__).resolve().parents[1] / "data" / "gold.csv"
with GOLD.open(encoding="utf-8", newline="") as fh:
    ROWS = list(csv.DictReader(fh))


def test_the_gold_set_is_large_enough() -> None:
    assert len(ROWS) >= 200


@pytest.mark.parametrize("row", ROWS, ids=[r["text"] for r in ROWS])
def test_gold(row: dict[str, str]) -> None:
    d = read(row["text"])
    got = {
        "status": d.status,
        "start": "" if d.start is None else str(d.start),
        "end": "" if d.end is None else str(d.end),
        "label": d.label,
        "rules": " ".join(d.rules),
    }
    assert got == {k: row[k] for k in got}, d.reason
