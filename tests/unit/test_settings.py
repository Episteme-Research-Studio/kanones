"""Settings: the conventions a scholar may set differently, validated and loadable."""

from __future__ import annotations

from pathlib import Path

import pytest

from kanones import InputError
from kanones.settings import DEFAULT, Settings, load_settings, settings_from


def test_defaults_are_the_rulebook_defaults() -> None:
    assert (
        Settings(
            circa_years=25,
            parts="thirds",
            signed_numbers="historical",
            default_era=None,
            split_year="attic",
            open_inclusive=True,
            periods=None,
            circa_percent=10,
            length_system=None,
            volume_system=None,
            weight_system=None,
            standards=None,
        )
        == DEFAULT
    )


def test_settings_from_a_mapping() -> None:
    s = settings_from({"circa_years": 10, "parts": "quarters", "default_era": "BC"})
    assert (s.circa_years, s.parts, s.default_era) == (10, "quarters", "BC")


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ({"circa_years": -1}, "circa_years"),
        ({"circa_years": True}, "circa_years"),
        ({"parts": "halves"}, "parts"),
        ({"signed_numbers": "roman"}, "signed_numbers"),
        ({"default_era": "CE"}, "default_era"),
        ({"split_year": "julian"}, "split_year"),
        ({"open_inclusive": "yes"}, "open_inclusive"),
        ({"periods": 3}, "periods"),
        ({"colour": "red"}, "unknown setting 'colour'"),
    ],
)
def test_bad_settings_name_the_setting(given: dict[str, object], message: str) -> None:
    with pytest.raises(InputError, match=message):
        settings_from(given)


def test_describe_lists_every_setting() -> None:
    assert DEFAULT.describe() == (
        "circa_years = 25; parts = thirds; signed_numbers = historical; default_era = none; "
        "split_year = attic; open_inclusive = true; periods = built-in; circa_percent = 10; "
        "length_system = none; volume_system = none; weight_system = none; standards = built-in"
    )


def test_load_from_toml(tmp_path: Path) -> None:
    p = tmp_path / "kanones.toml"
    p.write_text(
        '# my project\ncirca_years = 10\nparts = "quarters"\nopen_inclusive = false\n', encoding="utf-8"
    )
    s = load_settings(p)
    assert (s.circa_years, s.parts, s.open_inclusive) == (10, "quarters", False)


def test_periods_path_is_relative_to_the_settings_file(tmp_path: Path) -> None:
    p = tmp_path / "kanones.toml"
    p.write_text('periods = "my-periods.csv"\n', encoding="utf-8")
    assert load_settings(p).periods == str(tmp_path / "my-periods.csv")


def test_load_names_the_file_on_bad_toml(tmp_path: Path) -> None:
    p = tmp_path / "kanones.toml"
    p.write_text("circa_years = = 3\n", encoding="utf-8")
    with pytest.raises(InputError, match=r"kanones\.toml"):
        load_settings(p)


def test_load_rejects_tables(tmp_path: Path) -> None:
    p = tmp_path / "kanones.toml"
    p.write_text("[section]\ncirca_years = 3\n", encoding="utf-8")
    with pytest.raises(InputError, match="flat"):
        load_settings(p)


def test_load_names_the_file_on_a_bad_value(tmp_path: Path) -> None:
    p = tmp_path / "kanones.toml"
    p.write_text("circa_years = -4\n", encoding="utf-8")
    with pytest.raises(InputError, match=r"kanones\.toml: circa_years"):
        load_settings(p)
