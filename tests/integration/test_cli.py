"""The command line, called as a user would call it."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from kanones import __version__
from kanones.cli import main


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    code = main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def test_parse_prints_the_reading_and_reason(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "date", "c. 350 BC", "4th c.")
    assert code == 0
    assert "c. 350 BC  ->  375–325 BC  [T01 T03]" in out
    assert '375–325 BC: a year with "c.", 25 years each way' in out
    assert "4th c.  ->  ambiguous  [T15]" in out


def test_parse_json(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "date", "--json", "366/5 BC")
    assert code == 0
    got = json.loads(out)
    assert got[0]["start"] == -366
    assert got[0]["edtf"] == "-0365/-0364"


def test_parse_with_settings(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    s = tmp_path / "kanones.toml"
    s.write_text('default_era = "BC"\n', encoding="utf-8")
    _, out, _ = run(capsys, "date", "--settings", str(s), "4th c.")
    assert "400–301 BC" in out


def test_read_a_table(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    src = tmp_path / "corpus.csv"
    src.write_text("id,date\nA,c. 350 BC\nB,4th c.\n", encoding="utf-8")
    code, out, _ = run(capsys, "read", str(src), "--date", "date")
    assert code == 0
    dst = tmp_path / "corpus.kanones.csv"
    assert dst.exists()
    assert "date: 2 rows: 1 read, 1 ambiguous, 0 unreadable, 0 empty" in out
    with dst.open(encoding="utf-8") as fh:
        assert next(csv.DictReader(fh))["date_label"] == "375–325 BC"


def test_read_with_slices(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    src = tmp_path / "c.csv"
    src.write_text("date\n2nd half of the 4th c. BC\n", encoding="utf-8")
    sl = tmp_path / "slices.csv"
    sl.write_text("label,start,end\nI,-355,-323\n", encoding="utf-8")
    out = tmp_path / "o.csv"
    code, _, _ = run(capsys, "read", str(src), "--date", "date", "--slices", str(sl), "--out", str(out))
    assert code == 0
    with out.open(encoding="utf-8") as fh:
        assert next(csv.DictReader(fh))["date_w_I"] == "0.560000"


def test_input_errors_are_reported_without_a_traceback(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    src = tmp_path / "c.csv"
    src.write_text("when\n350 BC\n", encoding="utf-8")
    code, _, err = run(capsys, "read", str(src), "--date", "date")
    assert code == 1
    assert err.startswith("kanones: no column 'date'")
    assert "Traceback" not in err


def test_missing_file(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, _, err = run(capsys, "read", str(tmp_path / "nope.csv"), "--date", "date")
    assert code == 1
    assert "nope.csv" in err


def test_rules_and_explain(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "rules")
    assert code == 0
    assert out.count("\n") == 30
    assert out.startswith("Dates\nT01  A year")
    assert "Measures\nM01  A quantity and a unit" in out
    code, out, _ = run(capsys, "explain", "t07")
    assert code == 0
    assert "T07  Early, middle or late" in out
    assert "Settings: parts" in out
    assert "early 4th c. BC  ->  400–367 BC" in out


def test_explain_unknown_rule(capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = run(capsys, "explain", "T99")
    assert code == 1
    assert "no rule T99" in err


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0
    assert capsys.readouterr().out.strip() == f"kanones {__version__}"


def test_no_command_shows_help(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys)
    assert code == 2
    assert "usage: kanones" in out


def test_measure(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "measure", "3 Attic stades", "3 stades")
    assert code == 0
    assert "3 Attic stades  ->  529.2–532.8 m  [M01 M03 M09]" in out
    assert "3 stades  ->  ambiguous  [M10]" in out
    code, out, _ = run(capsys, "measure", "--json", "a mina, Aeginetan")
    assert json.loads(out)[0]["low"] == 610.0


def test_read_a_measure_column(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    src = tmp_path / "w.csv"
    src.write_text("weight\n2 Attic talents\n", encoding="utf-8")
    code, out, _ = run(capsys, "read", str(src), "--measure", "weight")
    assert code == 0
    assert "weight: 1 rows: 1 read" in out
    with (tmp_path / "w.kanones.csv").open(encoding="utf-8") as fh:
        assert next(csv.DictReader(fh))["weight_label"] == "50.40–51.96 kg"


def test_explain_a_measure_rule(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "explain", "m10")
    assert code == 0
    assert "M10  No standard named" in out
