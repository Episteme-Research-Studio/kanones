"""Tables: a CSV in, the same CSV with Kanones's columns added."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from kanones import InputError
from kanones.dates.weights import slices_from
from kanones.table import annotate_rows, annotate_table


def write(tmp: Path, text: str, name: str = "in.csv") -> Path:
    p = tmp / name
    p.write_text(text, encoding="utf-8")
    return p


def rows(p: Path) -> list[dict[str, str]]:
    with p.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_adds_columns_and_keeps_the_original(tmp_path: Path) -> None:
    src = write(tmp_path, "id,date\nA,c. 350 BC\nB,4th c.\nC,\nD,Hekatomnid\n")
    out = tmp_path / "out.csv"
    summary = annotate_table(src, out, dates=["date"])
    got = rows(out)
    assert [r["date"] for r in got] == ["c. 350 BC", "4th c.", "", "Hekatomnid"]
    assert [r["date_status"] for r in got] == ["read", "ambiguous", "empty", "unreadable"]
    assert got[0]["date_start"] == "-375"
    assert list(got[0])[:3] == ["id", "date", "date_status"]
    assert summary == {"date": {"read": 1, "ambiguous": 1, "unreadable": 1, "empty": 1}}


def test_weights_columns(tmp_path: Path) -> None:
    src = write(tmp_path, "date\n2nd half of the 4th c. BC\nafter 366 BC\n")
    out = tmp_path / "out.csv"
    annotate_table(src, out, dates=["date"], slices=slices_from([("I", -355, -323)]))
    got = rows(out)
    assert (got[0]["date_w_I"], got[0]["date_w_outside"]) == ("0.560000", "0.440000")
    assert (got[1]["date_w_I"], got[1]["date_w_outside"]) == ("", "")


def test_missing_column_lists_the_columns(tmp_path: Path) -> None:
    src = write(tmp_path, "id,when\nA,350 BC\n")
    with pytest.raises(InputError, match=r"no column 'date'; the columns are: id, when"):
        annotate_table(src, tmp_path / "out.csv", dates=["date"])


def test_refuses_to_overwrite_existing_columns(tmp_path: Path) -> None:
    src = write(tmp_path, "date,date_status\n350 BC,x\n")
    with pytest.raises(InputError, match="already has a column 'date_status'"):
        annotate_table(src, tmp_path / "out.csv", dates=["date"])


def test_refuses_to_write_over_the_input(tmp_path: Path) -> None:
    src = write(tmp_path, "date\n350 BC\n")
    with pytest.raises(InputError, match="would overwrite the input"):
        annotate_table(src, src, dates=["date"])


def test_rows_in_memory() -> None:
    header, out = annotate_rows(["date"], [{"date": "366/5 BC"}], dates=["date"])
    assert header[0] == "date"
    assert out[0]["date_label"] == "366–365 BC"


def test_a_short_row_is_named(tmp_path: Path) -> None:
    src = write(tmp_path, "id,date\nA\n")
    with pytest.raises(InputError, match="row 2 has 1 field"):
        annotate_table(src, tmp_path / "out.csv", dates=["date"])


def test_dates_and_measures_together(tmp_path: Path) -> None:
    src = write(tmp_path, "id,date,length\nA,c. 350 BC,3 Attic stades\nB,366/5,3 stades\n")
    out = tmp_path / "out.csv"
    summary = annotate_table(src, out, dates=["date"], measures=["length"])
    got = rows(out)
    assert (got[0]["length_low"], got[0]["length_high"], got[0]["length_unit"]) == ("529.2", "532.8", "m")
    assert got[1]["length_status"] == "ambiguous"
    assert list(got[0])[:4] == ["id", "date", "length", "date_status"]
    assert summary["length"] == {"read": 1, "ambiguous": 1, "unreadable": 0, "empty": 0}


def test_at_least_one_column() -> None:
    with pytest.raises(InputError, match="at least one date or measure column"):
        annotate_rows(["a"], [], dates=[], measures=[])
