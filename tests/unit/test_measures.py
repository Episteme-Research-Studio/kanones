"""Measures: every rule M01 to M12, statuses, ranges and reasons."""

from __future__ import annotations

from pathlib import Path

import pytest

from kanones import InputError, read_measure, settings_from
from kanones.measures.read import MeasureReader, fmt

READ = [
    # (text, label, unit, system, dimension, rules)
    ("3 Attic stades", "529.2–532.8 m", "m", "attic", "length", "M01 M03 M09"),
    ("3 stades, Doric", "585.0–590.4 m", "m", "doric", "length", "M01 M03 M09"),
    ("20 Roman miles", "29.40–29.70 km", "m", "roman", "length", "M01 M03 M09"),
    ("20 m.p.", "29.40–29.70 km", "m", "roman", "length", "M01 M09 M10"),
    ("3 pedes", "0.8820–0.8910 m", "m", "roman", "length", "M01 M09 M10"),
    ("Attic foot", "0.2940–0.2960 m", "m", "attic", "length", "M01 M03 M09"),
    ("1½ Roman feet", "0.4410–0.4455 m", "m", "roman", "length", "M01 M02 M03 M09"),
    ("1 1/2 Roman feet", "0.4410–0.4455 m", "m", "roman", "length", "M01 M02 M03 M09"),
    ("3 Doric feet 4 dactyls", "1.056–1.066 m", "m", "doric", "length", "M01 M03 M04 M09"),
    ("3 feet and 4 dactyls, Doric", "1.056–1.066 m", "m", "doric", "length", "M01 M03 M04 M09"),
    ("30–40 Attic stades", "5.292–7.104 km", "m", "attic", "length", "M01 M03 M05 M09"),
    ("c. 30 Attic stades", "4.763–5.861 km", "m", "attic", "length", "M01 M03 M06 M09"),
    ("30 Attic stades?", "5.292–5.328 km", "m", "attic", "length", "M01 M03 M07 M09"),
    ("1 iugerum", "2489–2540 m²", "m2", "roman", "area", "M01 M08 M09 M10"),
    ("200 iugera", "49.79–50.81 ha", "m2", "roman", "area", "M01 M08 M09 M10"),
    ("3 sextarii", "1.588–1.637 l", "l", "roman", "volume", "M01 M08 M09 M10"),
    ("a medimnos", "49.92–53.76 l", "l", "attic", "volume", "M01 M02 M09 M10"),
    ("a mina, Aeginetan", "610.0–620.0 g", "g", "aeginetan", "weight", "M01 M02 M03 M09"),
    ("half a mina, Attic", "210.0–216.5 g", "g", "attic", "weight", "M01 M02 M03 M09"),
    ("2 talents 3,000 drachms, Attic", "63.00–64.95 kg", "g", "attic", "weight", "M01 M03 M04 M09"),
    ("2 talents of silver, Attic", "50.40–51.96 kg", "g", "attic", "weight", "M01 M03 M09"),
    ("3 Rhodian tetradrachms", "45.60–46.80 g", "g", "chian", "weight", "M01 M03 M09"),
    ("12 librae", "3.924–3.948 kg", "g", "roman", "weight", "M01 M09 M10"),
]


@pytest.mark.parametrize(("text", "label", "unit", "system", "dimension", "rules"), READ)
def test_reads(text: str, label: str, unit: str, system: str, dimension: str, rules: str) -> None:  # noqa: PLR0913, PLR0917
    m = read_measure(text)
    got = (m.status, m.label, m.unit, m.system, m.dimension, " ".join(m.rules))
    assert got == ("read", label, unit, system, dimension, rules), m.reason


def test_values_are_exact_products() -> None:
    m = read_measure("3 Attic stades")
    assert m.low == pytest.approx(3 * 600 * 0.294)
    assert m.high == pytest.approx(3 * 600 * 0.296)
    assert m.source.startswith("The class of Greek feet of 294-296 mm")


def test_no_standard_named_is_ambiguous() -> None:
    m = read_measure("3 stades")
    assert (m.status, m.rules) == ("ambiguous", ("M10",))
    assert m.readings_label == (
        "Attic: 529.2–532.8 m | Doric: 585.0–590.4 m | Olympic: 576.7–576.9 m | Samian: 626.4–630.0 m"
    )
    assert "name the standard, or set length_system" in m.reason


def test_one_word_two_kinds_of_measure() -> None:
    m = read_measure("3 Attic plethra")
    assert (m.status, m.rules) == ("ambiguous", ("M11",))
    assert m.readings_label == "Attic area: 2593–2628 m² | Attic length: 88.20–88.80 m"
    u = read_measure("an uncia")
    assert (u.status, u.readings_label) == (
        "ambiguous",
        "Roman length: 0.02450–0.02475 m | Roman weight: 27.25–27.42 g",
    )


def test_a_stater_differs_by_standard() -> None:
    m = read_measure("a stater")
    assert m.status == "ambiguous"
    assert m.readings_label == "Aeginetan: 12.20–12.40 g | Corinthian: 8.610–8.730 g"


def test_default_system_settles_it() -> None:
    m = read_measure("3 stades", settings_from({"length_system": "attic"}))
    assert (m.status, m.label, m.rules) == ("read", "529.2–532.8 m", ("M01", "M09", "M10"))
    assert "no standard named, read as Attic (M10; length_system = attic)" in m.reason


def test_a_default_that_does_not_fit_leaves_it_ambiguous() -> None:
    assert read_measure("3 stades", settings_from({"length_system": "roman"})).status == "ambiguous"


def test_circa_percent() -> None:
    m = read_measure("c. 30 Attic stades", settings_from({"circa_percent": 0}))
    assert m.label == "5.292–5.328 km"
    assert m.approximate


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("3 bananas", 'no rule reads "bananas"'),
        ("3 Ionic feet", "name the standard: Attic, Doric, Samian or Olympic"),
        ("3 Roman stades", "the Roman standard has no unit stades"),
        ("3 Attic Roman feet", "it names two standards: Attic and Roman"),
        ("40–30 Attic stades", "the range runs backwards"),
        ("3 feet 2 drachms", "no single standard has all of these units"),
        ("3", "no unit"),
        ("Attic", "no unit"),
        ("3 feet 4", "a quantity without a unit"),
        ("3 feet feet", "a quantity with two units"),
        ("0/0 feet", "not a quantity"),
    ],
)
def test_unreadable_says_why(text: str, why: str) -> None:
    m = read_measure(text)
    assert (m.status, m.rules) == ("unreadable", ("M12",))
    assert why in m.reason


def test_empty() -> None:
    m = read_measure("  ")
    assert (m.status, m.label, m.reason) == ("empty", "", "")


def test_reason_for_a_single_term() -> None:
    assert read_measure("3 Attic stades").reason == (
        "529.2–532.8 m: 3 × stadion (600 feet each) on the Attic standard, "
        "foot = 0.294–0.296 m (M01, M03, M09)."
    )


def test_reason_for_a_range_and_circa() -> None:
    assert read_measure("c. 30–40 Attic stades").reason == (
        "4.763–7.814 km: a range (M05) from 30 to 40 × stadion (600 feet each) on the Attic standard, "
        'foot = 0.294–0.296 m (M01, M03, M09); "c." widens it by 10% each way (M06; circa_percent = 10).'
    )


def test_as_row() -> None:
    row = read_measure("a mina, Aeginetan").as_row("w")
    assert row["w_status"] == "read"
    assert (row["w_low"], row["w_high"], row["w_unit"]) == ("610", "620", "g")
    assert (row["w_system"], row["w_dimension"]) == ("aeginetan", "weight")
    assert row["w_label"] == "610.0–620.0 g"
    assert row["w_source"] == "Stater of 12.2-12.4 g, drachm of 6.1-6.2 g"
    assert list(row) == [
        f"w_{c}"
        for c in (
            "status",
            "low",
            "high",
            "unit",
            "label",
            "system",
            "dimension",
            "approximate",
            "uncertain",
            "rules",
            "reason",
            "source",
            "readings",
        )
    ]


def write(tmp: Path, text: str) -> Path:
    p = tmp / "standards.csv"
    p.write_text(text, encoding="utf-8")
    return p


def test_a_users_standards_replace_the_built_in_values(tmp_path: Path) -> None:
    p = write(tmp_path, "system,dimension,low,high,source\nattic,length,0.308,0.308,Cuntz 1923\n")
    m = MeasureReader(settings_from({"standards": str(p)})).read("1 Attic stade")
    assert (m.label, m.source) == ("184.8 m", "Cuntz 1923")


@pytest.mark.parametrize(
    ("csv", "message"),
    [
        ("system,dimension,low,source\nattic,length,1,x\n", "missing column 'high'"),
        (
            "system,dimension,low,high,source\nnowhere,length,1,2,x\n",
            "row 2: no standard 'nowhere' for length",
        ),
        ("system,dimension,low,high,source\nattic,length,x,2,s\n", "row 2, column 'low'"),
        ("system,dimension,low,high,source\nattic,length,3,2,s\n", "row 2: high 2 is below low 3"),
        ("system,dimension,low,high,source\nattic,length,0,2,s\n", "row 2, column 'low': must be above 0"),
        ("system,dimension,low,high,source\nattic,length,1,2,\n", "row 2, column 'source'"),
    ],
)
def test_bad_standards_files(tmp_path: Path, csv: str, message: str) -> None:
    with pytest.raises(InputError, match=message):
        MeasureReader(settings_from({"standards": str(write(tmp_path, csv))}))


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ({"circa_percent": -1}, "circa_percent"),
        ({"length_system": "aeginetan"}, "length_system"),
        ({"volume_system": "doric"}, "volume_system"),
        ({"weight_system": "samian"}, "weight_system"),
        ({"standards": 4}, "standards"),
    ],
)
def test_measure_settings_are_checked(given: dict[str, object], message: str) -> None:
    with pytest.raises(InputError, match=message):
        settings_from(given)


def test_zero_formats_as_zero() -> None:
    assert fmt(0) == "0"


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("1 - 2 - 3 Attic feet", "more than one range dash"),
        ("3 Attic feet and 1 iugerum", "the Attic standard does not have all of these units"),
        ("3 Attic iugera", "the Attic standard has no unit iugera"),
    ],
)
def test_more_unreadable_reasons(text: str, why: str) -> None:
    assert read_measure(text).reason == f"Unreadable (M12): {why}."


def test_number_range_and_term_range_reasons() -> None:
    assert read_measure("3 to 5 Attic stades").reason == (
        "529.2–888.0 m: a range (M05) from 3 to 5 × stadion (600 feet each) on the Attic standard, "
        "foot = 0.294–0.296 m (M01, M03, M09)."
    )
    m = read_measure("2 Attic feet 3 palms - 3 Attic feet")
    assert (m.label, m.rules) == ("0.8085–0.8880 m", ("M01", "M03", "M04", "M05", "M09"))
    assert "from 2 × pous (1 foot each) + 3 × palaiste (1/4 foot each) to 3 × pous" in m.reason


@pytest.mark.parametrize(
    ("text", "part"),
    [
        ("2 iugera", "(28800 square feet each)"),
        ("1 Attic talent", "(6000 drachms each)"),
        ("1 Attic medimnos", "(192 kotylai each)"),
        ("1 Attic foot", "(1 foot each)"),
        ("3 sextarii", "(1/48 cubic foot each)"),
    ],
)
def test_the_base_unit_is_plural_only_above_one(text: str, part: str) -> None:
    assert part in read_measure(text).reason


def test_the_service_fields_carry_no_floating_point_noise() -> None:
    flat = read_measure("3 Attic stades").as_flat()
    assert (flat["low"], flat["high"]) == (529.2, 532.8)
    assert read_measure("").as_flat()["low"] is None
