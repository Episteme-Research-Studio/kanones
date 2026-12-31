"""Reading: every rule of the rulebook, its statuses, and its reasons."""

from __future__ import annotations

import pytest

from terminus import read, settings_from

READ = [
    # T01 years
    ("350 BC", -350, -350, "T01"),
    ("AD 14", 14, 14, "T01"),
    ("14 CE", 14, 14, "T01"),
    ("1 BC", -1, -1, "T01"),
    # T02 signed numbers
    ("-350", -350, -350, "T02"),
    ("−350", -350, -350, "T02"),
    ("c. -350", -375, -325, "T02 T03"),
    # T03 circa
    ("c. 350 BC", -375, -325, "T01 T03"),
    ("ca. 10 BC", -35, 16, "T01 T03"),
    ("c. AD 14", -12, 39, "T01 T03"),
    # T04 uncertain
    ("350 BC?", -350, -350, "T01 T04"),
    # T05 decades
    ("350s BC", -359, -350, "T05"),
    ("AD 350s", 350, 359, "T05"),
    ("0s AD", 1, 9, "T05"),
    # T06 centuries
    ("4th c. BC", -400, -301, "T06"),
    ("fourth century BC", -400, -301, "T06"),
    ("4th century AD", 301, 400, "T06"),
    ("1st c. BC", -100, -1, "T06"),
    ("1st c. AD", 1, 100, "T06"),
    # T07 parts, in thirds
    ("early 4th c. BC", -400, -367, "T06 T07"),
    ("mid-4th c. BC", -366, -334, "T06 T07"),
    ("late 4th c. BC", -333, -301, "T06 T07"),
    ("early 4th c. AD", 301, 334, "T06 T07"),
    ("late 4th c. AD", 368, 400, "T06 T07"),
    # T08 halves, T09 quarters
    ("first half of the 4th c. BC", -400, -351, "T06 T08"),
    ("2nd half of the 4th c. BC", -350, -301, "T06 T08"),
    ("1st quarter of the 4th c. BC", -400, -376, "T06 T09"),
    ("3rd quarter of the 4th c. BC", -350, -326, "T06 T09"),
    ("last quarter of the 4th c. BC", -325, -301, "T06 T09"),
    # T10 ranges
    ("400–350 BC", -400, -350, "T01 T10"),
    ("450–25 BC", -450, -425, "T01 T10"),
    ("4th–3rd c. BC", -400, -201, "T06 T10"),
    ("late 5th–early 4th c. BC", -433, -367, "T06 T07 T10"),
    ("27 BC–AD 14", -27, 14, "T01 T10"),
    ("AD 14–37", 14, 37, "T01 T10"),
    ("-400 - -350", -400, -350, "T02 T10"),
    ("Classical–Hellenistic", -480, -31, "T10 T14"),
    # T12 split years, T13 Olympiads
    ("366/5 BC", -366, -365, "T12"),
    ("366/65 BC", -366, -365, "T12"),
    ("AD 14/15", 14, 15, "T12"),
    ("Ol. 100.1", -380, -379, "T13"),
    ("Ol. 1.1", -776, -775, "T13"),
    ("Ol. 100", -380, -376, "T13"),
    # T14 periods
    ("Classical", -480, -323, "T14"),
    ("Hellenistic period", -323, -31, "T14"),
    ("Late Classical", -400, -323, "T14"),
    ("Augustan", -27, 14, "T14"),
]


@pytest.mark.parametrize(("text", "start", "end", "rules"), READ)
def test_reads(text: str, start: int, end: int, rules: str) -> None:
    d = read(text)
    assert (d.status, d.start, d.end, " ".join(d.rules)) == ("read", start, end, rules), d.reason


@pytest.mark.parametrize(
    ("text", "start", "end"),
    [("after 366 BC", -366, None), ("post 366/5 BC", -365, None), ("before 323 BC", None, -323)],
)
def test_open_ranges(text: str, start: int | None, end: int | None) -> None:
    d = read(text)
    assert (d.status, d.start, d.end) == ("read", start, end)
    assert "T11" in d.rules


def test_open_ranges_exclusive() -> None:
    s = settings_from({"open_inclusive": False})
    assert (read("after 366 BC", s).start, read("before 323 BC", s).end) == (-365, -324)


def test_a_split_year_with_a_lower_second_year_can_only_be_bc() -> None:
    d = read("366/5")
    assert (d.status, d.start, d.end) == ("read", -366, -365)
    assert "T15" in d.rules
    assert "only BC fits" in d.reason


@pytest.mark.parametrize(
    ("text", "readings"),
    [
        ("4th c.", ((-400, -301), (301, 400))),
        ("350", ((-350, -350), (350, 350))),
        ("c. 350", ((-375, -325), (325, 375))),
    ],
)
def test_no_era_is_ambiguous(text: str, readings: tuple[tuple[int, int], ...]) -> None:
    d = read(text)
    assert (d.status, d.start, d.end, d.rules) == ("ambiguous", None, None, ("T15",))
    assert d.readings == readings
    assert "set default_era" in d.reason


def test_default_era_settles_it() -> None:
    d = read("4th c.", settings_from({"default_era": "BC"}))
    assert (d.status, d.start, d.end) == ("read", -400, -301)
    assert d.rules == ("T06", "T15")
    assert "default_era = BC" in d.reason


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("Hekatomnid?", 'no rule reads "Hekatomnid?"'),
        ("350–400 BC", "ends before it starts"),
        ("366/7 BC", "is not a split year"),
        ("0 BC", "no year 0"),
        ("0th c. BC", "no century 0"),
        ("Ol. 100.5", "year 1 to 4"),
        ("Ol. 0", "Olympiad 1"),
        ("-350 BC", "takes no era"),
        ("Classical BC", "takes no era"),
        ("Ol. 100.1 BC", "takes no era"),
        ("350 BC AD", "both BC and AD"),
        ("-0", "no year 0"),
        ("12000 BC", "from 9999 BC to AD 9999"),
        ("c. AD 9990", "from 9999 BC to AD 9999"),
        ("123456789012345678901234567890", "from 9999 BC to AD 9999"),
    ],
)
def test_unreadable_says_why(text: str, why: str) -> None:
    d = read(text)
    assert (d.status, d.start, d.end, d.rules) == ("unreadable", None, None, ("T16",))
    assert why in d.reason


@pytest.mark.parametrize("text", ["", "   ", "\t"])
def test_empty(text: str) -> None:
    d = read(text)
    assert (d.status, d.rules, d.reason, d.label, d.edtf) == ("empty", (), "", "", "")


def test_reason_and_label_for_circa() -> None:
    d = read("c. 350 BC")
    assert d.label == "375–325 BC"
    assert d.edtf == "-0374/-0324"
    assert d.approximate
    assert not d.uncertain
    assert d.reason == '375–325 BC: a year with "c.", 25 years each way (T01, T03; circa_years = 25).'


def test_reason_for_a_range() -> None:
    assert read("late 5th–early 4th c. BC").reason == (
        "433–367 BC: a range (T10) from the late third of a century (T06, T07; parts = thirds), 433–401 BC, "
        "to the early third of a century (T06, T07; parts = thirds), 400–367 BC."
    )


def test_reason_for_uncertain() -> None:
    d = read("350 BC?")
    assert (d.uncertain, d.edtf) == (True, "-0349?")
    assert d.reason == '350 BC: a year (T01); "?" marks it uncertain (T04).'


def test_quarters_setting() -> None:
    s = settings_from({"parts": "quarters"})
    got = [(read(t, s).start, read(t, s).end) for t in ("early 4th c. BC", "mid 4th c. BC", "late 4th c. BC")]
    assert got == [(-400, -376), (-375, -326), (-325, -301)]
    assert "parts = quarters" in read("mid 4th c. BC", s).reason


def test_circa_setting() -> None:
    s = settings_from({"circa_years": 10})
    assert (read("c. 350 BC", s).start, read("c. 350 BC", s).end) == (-360, -340)


def test_astronomical_signed_numbers() -> None:
    s = settings_from({"signed_numbers": "astronomical"})
    assert read("-349", s).start == -350
    assert read("-1", s).start == -2


def test_split_year_none_marks_it_uncertain() -> None:
    d = read("366/5 BC", settings_from({"split_year": "none"}))
    assert (d.start, d.end, d.uncertain) == (-366, -365, True)
    assert "split_year = none" in d.reason


def test_circa_on_a_century_is_approximate_but_not_widened() -> None:
    d = read("c. 4th c. BC")
    assert (d.start, d.end, d.approximate, d.edtf) == (-400, -301, True, "-0399~/-0300~")
    assert d.rules == ("T03", "T06")


def test_dating_as_row() -> None:
    row = read("366/5 BC").as_row("date")
    assert row == {
        "date_status": "read",
        "date_start": "-366",
        "date_end": "-365",
        "date_label": "366–365 BC",
        "date_edtf": "-0365/-0364",
        "date_approximate": "false",
        "date_uncertain": "false",
        "date_rules": "T12",
        "date_reason": "366–365 BC: an Attic civic year, midsummer to midsummer (T12; split_year = attic).",
        "date_readings": "",
    }


def test_ambiguous_row_lists_readings() -> None:
    assert read("4th c.").as_row("d")["d_readings"] == "400–301 BC | AD 301–400"


def test_as_flat_keeps_numbers_and_joins_lists() -> None:
    flat = read("c. 350 BC").as_flat()
    assert (flat["start"], flat["end"], flat["rules"], flat["approximate"]) == (-375, -325, "T01 T03", True)
    assert read("4th c.").as_flat()["readings"] == "400–301 BC | AD 301–400"


def test_a_range_where_only_one_end_needs_an_era() -> None:
    d = read("Severan–4th c.")
    assert (d.status, d.start, d.end) == ("read", 193, 400)
    assert "only AD fits" in d.reason
    assert read("Classical–early 3rd c.").status == "ambiguous"
    assert read("Classical–early 3rd c. BC").end == -267
    assert read("429/8 - -115").label == "429–115 BC"


def test_an_impossible_end_of_a_range_gives_its_reason() -> None:
    d = read("-350 BC–300 BC")
    assert d.status == "unreadable"
    assert "takes no era" in d.reason
