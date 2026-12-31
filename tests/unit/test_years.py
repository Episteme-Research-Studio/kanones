"""Year arithmetic: historical years have no year 0; EDTF counts astronomically."""

from __future__ import annotations

import pytest

from kanones.dates.years import (
    add,
    edtf_range,
    edtf_year,
    from_astronomical,
    label_range,
    label_year,
    span,
    to_astronomical,
)


@pytest.mark.parametrize(
    ("historical", "astronomical"),
    [(-1, 0), (-2, -1), (-350, -349), (-776, -775), (1, 1), (14, 14), (2026, 2026)],
)
def test_conversion_both_ways(historical: int, astronomical: int) -> None:
    assert to_astronomical(historical) == astronomical
    assert from_astronomical(astronomical) == historical


def test_year_zero_is_not_a_historical_year() -> None:
    with pytest.raises(ValueError, match="no year 0"):
        to_astronomical(0)


@pytest.mark.parametrize(
    ("year", "n", "expected"),
    [(-1, 1, 1), (1, -1, -1), (-350, 25, -325), (-350, -25, -375), (-10, 20, 11), (5, -10, -6)],
)
def test_add_skips_year_zero(year: int, n: int, expected: int) -> None:
    assert add(year, n) == expected


@pytest.mark.parametrize(
    ("start", "end", "n"),
    [(-400, -301, 100), (-1, 1, 2), (-350, -350, 1), (-27, 14, 41), (301, 400, 100)],
)
def test_span_counts_inclusive_years(start: int, end: int, n: int) -> None:
    assert span(start, end) == n


@pytest.mark.parametrize(("year", "label"), [(-350, "350 BC"), (14, "AD 14"), (-1, "1 BC"), (1, "AD 1")])
def test_label_year(year: int, label: str) -> None:
    assert label_year(year) == label


@pytest.mark.parametrize(
    ("start", "end", "label"),
    [
        (-400, -301, "400–301 BC"),
        (301, 400, "AD 301–400"),
        (-27, 14, "27 BC–AD 14"),
        (-350, -350, "350 BC"),
        (-366, None, "366 BC or later"),
        (None, -323, "323 BC or earlier"),
        (14, None, "AD 14 or later"),
    ],
)
def test_label_range(start: int | None, end: int | None, label: str) -> None:
    assert label_range(start, end) == label


@pytest.mark.parametrize(
    ("year", "text"), [(-350, "-0349"), (-1, "0000"), (14, "0014"), (2026, "2026"), (-10000, "-9999")]
)
def test_edtf_year(year: int, text: str) -> None:
    assert edtf_year(year) == text


@pytest.mark.parametrize(
    ("start", "end", "uncertain", "approximate", "text"),
    [
        (-350, -350, False, False, "-0349"),
        (-375, -325, False, False, "-0374/-0324"),
        (-366, None, False, False, "-0365/.."),
        (None, -323, False, False, "../-0322"),
        (-350, -350, True, False, "-0349?"),
        (-400, -301, False, True, "-0399~/-0300~"),
        (-400, -301, True, True, "-0399%/-0300%"),
    ],
)
def test_edtf_range(
    start: int | None, end: int | None, uncertain: bool, approximate: bool, text: str
) -> None:
    assert edtf_range(start, end, uncertain=uncertain, approximate=approximate) == text


def test_label_range_needs_one_end() -> None:
    with pytest.raises(ValueError, match="at least one end"):
        label_range(None, None)
