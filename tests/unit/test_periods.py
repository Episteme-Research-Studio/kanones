"""Named periods: the built-in table and the user's own."""

from __future__ import annotations

from pathlib import Path

import pytest

from kanones import InputError, Reader, settings_from
from kanones.dates.periods import BUILT_IN, Periods, load_periods


def test_built_in_table_is_well_formed() -> None:
    names = [p.name for p in BUILT_IN]
    assert len(names) == len(set(names))
    for p in BUILT_IN:
        assert p.start <= p.end
        assert 0 not in (p.start, p.end)
        assert p.source


def test_lookup_ignores_case_and_the_word_period() -> None:
    t = Periods(BUILT_IN)
    for text in ("classical", "classical period", "classical era"):
        hit = t.find(text)
        assert hit is not None
        assert (hit.start, hit.end) == (-480, -323)
    assert t.find("bronze") is None


def write(tmp: Path, text: str) -> Path:
    p = tmp / "periods.csv"
    p.write_text(text, encoding="utf-8")
    return p


def test_load_a_users_table(tmp_path: Path) -> None:
    p = write(tmp_path, "name,start,end,source\nHekatomnid,-392,-334,Hornblower 1982\n")
    t = load_periods(p)
    hit = t.find("hekatomnid")
    assert hit is not None
    assert (hit.start, hit.end, hit.source) == (-392, -334, "Hornblower 1982")


@pytest.mark.parametrize(
    ("csv", "message"),
    [
        ("name,start,source\nA,-1,x\n", "missing column 'end'"),
        ("name,start,end,source\nA,x,-1,s\n", "row 2, column 'start'"),
        ("name,start,end,source\nA,-1,-5,s\n", "row 2: end -5 is before start -1"),
        ("name,start,end,source\nA,0,5,s\n", "row 2, column 'start': there is no year 0"),
        ("name,start,end,source\n,-5,-1,s\n", "row 2, column 'name'"),
        ("name,start,end,source\nA,-5,-1,\n", "row 2, column 'source'"),
        ("name,start,end,source\nA,-5,-1,s\na,-9,-2,t\n", "row 3: the period 'a' is already in the table"),
    ],
)
def test_bad_tables_name_the_row_and_column(tmp_path: Path, csv: str, message: str) -> None:
    with pytest.raises(InputError, match=message):
        load_periods(write(tmp_path, csv))


def test_reader_uses_the_settings_table(tmp_path: Path) -> None:
    p = write(tmp_path, "name,start,end,source\nHekatomnid,-392,-334,Hornblower 1982\n")
    r = Reader(settings_from({"periods": str(p)}))
    d = r.read("Hekatomnid")
    assert (d.status, d.start, d.end) == ("read", -392, -334)
    assert "Hornblower 1982" in d.reason
    assert r.read("Classical").status == "unreadable"


def test_the_table_knows_its_size() -> None:
    assert len(Periods(BUILT_IN)) == len(BUILT_IN)
