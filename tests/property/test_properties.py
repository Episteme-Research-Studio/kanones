"""Properties that must hold for every input, not only for the examples."""

from __future__ import annotations

from itertools import pairwise

import pytest
from hypothesis import given
from hypothesis import strategies as st

from kanones import read, settings_from
from kanones.dates.weights import slices_from, weights
from kanones.dates.years import add, from_astronomical, span, to_astronomical

years = st.integers(min_value=-3000, max_value=2100).filter(lambda y: y != 0)
centuries = st.integers(min_value=1, max_value=30)
eras = st.sampled_from(["BC", "AD"])
texts = st.text(alphabet=st.characters(codec="utf-8"), max_size=40)


@given(years)
def test_astronomical_round_trip(y: int) -> None:
    assert from_astronomical(to_astronomical(y)) == y


@given(years, st.integers(min_value=-500, max_value=500))
def test_add_never_lands_on_year_zero(y: int, n: int) -> None:
    z = add(y, n)
    assert z != 0
    assert span(min(y, z), max(y, z)) == abs(n) + 1


@given(centuries, eras, st.sampled_from(["thirds", "quarters"]))
def test_parts_tile_the_century(n: int, era: str, parts: str) -> None:
    s = settings_from({"parts": parts})
    whole = read(f"{n}th century {era}", s)
    pieces = [read(f"{p} {n}th century {era}", s) for p in ("early", "mid", "late")]
    assert pieces[0].start == whole.start
    assert pieces[2].end == whole.end
    for a, b in pairwise(pieces):
        assert a.end is not None
        assert b.start == add(a.end, 1)
    assert sum(span(p.start, p.end) for p in pieces if p.start and p.end) == 100


@given(centuries, eras)
def test_halves_and_quarters_tile_the_century(n: int, era: str) -> None:
    whole = read(f"{n}th century {era}")
    for k, part in ((2, "half"), (4, "quarter")):
        pieces = [read(f"{i}th {part} of the {n}th century {era}") for i in range(1, k + 1)]
        assert pieces[0].start == whole.start
        assert pieces[-1].end == whole.end
        assert all(span(p.start, p.end) == 100 // k for p in pieces if p.start and p.end)


@given(texts)
def test_any_text_gets_a_status_and_never_raises(text: str) -> None:
    d = read(text)
    assert d.status in {"read", "ambiguous", "unreadable", "empty"}
    if d.status == "read":
        assert d.start is not None or d.end is not None
        if d.start is not None and d.end is not None:
            assert d.start <= d.end
        assert d.reason.startswith(d.label)
        assert d.reason.endswith(".")
    else:
        assert d.label == ""
        assert d.edtf == ""


@given(years, years)
def test_weights_sum_to_one(a: int, b: int) -> None:
    lo, hi = min(a, b), max(a, b)
    d = read(f"{-lo} BC" if lo < 0 else f"AD {lo}")
    slices = slices_from([("x", -500, -301), ("y", -300, -1), ("z", 1, 300)])
    w = weights(d, slices)
    assert abs(sum(w.values()) - 1.0) < 1e-5
    assert all(0.0 <= v <= 1.0 for v in w.values())
    assert hi >= lo


@given(texts)
def test_any_measure_text_gets_a_status_and_never_raises(text: str) -> None:
    from kanones import read_measure

    m = read_measure(text)
    assert m.status in {"read", "ambiguous", "unreadable", "empty"}
    if m.status == "read":
        assert m.low is not None
        assert m.high is not None
        assert 0 < m.low <= m.high
        assert m.reason.startswith(m.label)
    else:
        assert m.label == ""


@given(
    st.integers(min_value=1, max_value=10000),
    st.sampled_from(["stades", "feet", "cubits", "plethra"]),
    st.sampled_from(["Attic", "Doric", "Samian", "Olympic"]),
)
def test_measures_scale_with_the_quantity(n: int, unit: str, system: str) -> None:
    from kanones import read_measure

    one, many = read_measure(f"1 {system} {unit}"), read_measure(f"{n} {system} {unit}")
    assert one.status == many.status
    if one.status == "read":
        assert many.low == pytest.approx(n * one.low)  # type: ignore[operator]
        assert many.high == pytest.approx(n * one.high)  # type: ignore[operator]
