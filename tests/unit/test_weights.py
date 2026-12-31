"""Time slices and aoristic weights."""

from __future__ import annotations

from pathlib import Path

import pytest

from kanones import InputError, read
from kanones.dates.weights import Slice, load_slices, slices_from, weights

STUDY = slices_from(
    [
        ("480-455", -480, -455),
        ("454-413", -454, -413),
        ("412-388", -412, -388),
        ("387-356", -387, -356),
        ("355-323", -355, -323),
    ]
)


def test_second_half_of_the_fourth_century() -> None:
    w = weights(read("2nd half of the 4th c. BC"), STUDY)
    assert w == {
        "480-455": 0.0,
        "454-413": 0.0,
        "412-388": 0.0,
        "387-356": 0.0,
        "355-323": 0.56,
        "outside": 0.44,
    }


def test_one_year_falls_wholly_in_its_slice() -> None:
    w = weights(read("366/5 BC"), STUDY)
    assert w["387-356"] == 1.0
    assert sum(w.values()) == 1.0


def test_a_range_across_two_slices() -> None:
    # 390-380 BC: 3 years (390-388) in 412-388, 8 years (387-380) in 387-356
    w = weights(read("390–380 BC"), STUDY)
    assert (w["412-388"], w["387-356"], w["outside"]) == (round(3 / 11, 6), round(8 / 11, 6), 0.0)


def test_weights_need_a_read_closed_date() -> None:
    for text in ("after 366 BC", "4th c.", "Hekatomnid", ""):
        assert weights(read(text), STUDY) == {}


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ([("a", -400, -301), ("b", -350, -300)], "'b' overlaps 'a'"),
        ([("a", -300, -400)], "'a' ends before it starts"),
        ([("a", 0, 10)], "no year 0"),
        ([("a", -10, -1), ("a", 1, 10)], "'a' is named twice"),
        ([("outside", -10, -1)], "'outside' is reserved"),
        ([], "at least one slice"),
    ],
)
def test_bad_slices_are_named(given: list[tuple[str, int, int]], message: str) -> None:
    with pytest.raises(InputError, match=message):
        slices_from(given)


def test_slices_are_sorted_and_gaps_allowed() -> None:
    s = slices_from([("late", -300, -201), ("early", -500, -401)])
    assert [x.label for x in s] == ["early", "late"]
    assert s[0] == Slice("early", -500, -401)


def test_load_slices_from_csv(tmp_path: Path) -> None:
    p = tmp_path / "slices.csv"
    p.write_text("label,start,end\nI,-480,-455\nII,-454,-413\n", encoding="utf-8")
    assert [x.label for x in load_slices(p)] == ["I", "II"]


@pytest.mark.parametrize(
    ("csv", "message"),
    [
        ("label,start\nI,-480\n", "missing column 'end'"),
        ("label,start,end\nI,x,-455\n", "row 2, column 'start'"),
        ("label,start,end\n,-480,-455\n", "row 2, column 'label'"),
    ],
)
def test_bad_slice_files(tmp_path: Path, csv: str, message: str) -> None:
    p = tmp_path / "slices.csv"
    p.write_text(csv, encoding="utf-8")
    with pytest.raises(InputError, match=message):
        load_slices(p)
