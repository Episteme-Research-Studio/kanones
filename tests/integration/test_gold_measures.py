"""The measures gold set: expected readings worked out independently (tests/data/make_gold_measures.py)."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from kanones import read_measure

GOLD = Path(__file__).resolve().parents[1] / "data" / "gold_measures.csv"
with GOLD.open(encoding="utf-8", newline="") as fh:
    ROWS = list(csv.DictReader(fh))


def test_the_gold_set_is_large_enough() -> None:
    assert len(ROWS) >= 150


@pytest.mark.parametrize("row", ROWS, ids=[r["text"] for r in ROWS])
def test_gold(row: dict[str, str]) -> None:
    m = read_measure(row["text"]).as_row("x")
    got = {k: m[f"x_{k}"] for k in ("status", "low", "high", "unit", "system", "dimension", "rules")}
    assert got == {k: row[k] for k in got}, m["x_reason"]
