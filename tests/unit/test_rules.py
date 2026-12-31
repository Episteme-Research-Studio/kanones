"""The rulebook's examples are tests; every rule is used by the code and documented."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from kanones import read, read_measure
from kanones.rules import BY_ID, MEASURE_RULES, RULES

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = [(r.id, text, want) for r in (*RULES, *MEASURE_RULES) for text, want in r.examples]


@pytest.mark.parametrize(("rule", "text", "want"), EXAMPLES)
def test_every_example_reads_as_the_rulebook_says(rule: str, text: str, want: str) -> None:
    d = read_measure(text) if rule.startswith("M") else read(text)
    got = d.label if d.status == "read" else d.status
    assert got == want, d.reason
    assert rule in d.rules or (rule in ("T15", "M10") and d.status == "ambiguous"), d.rules


def test_ids_run_t01_to_t16_and_m01_to_m12() -> None:
    assert [r.id for r in RULES] == [f"T{i:02d}" for i in range(1, 17)]
    assert [r.id for r in MEASURE_RULES] == [f"M{i:02d}" for i in range(1, 13)]
    assert set(BY_ID) == {r.id for r in (*RULES, *MEASURE_RULES)}


def test_every_rule_id_in_the_code_is_in_the_rulebook() -> None:
    code = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "src" / "kanones").rglob("*.py"))
    assert set(re.findall(r"\b[TM]\d\d\b", code)) <= set(BY_ID)


def test_every_setting_named_in_the_rulebook_exists() -> None:
    from kanones import DEFAULT

    for r in (*RULES, *MEASURE_RULES):
        for s in r.settings:
            assert hasattr(DEFAULT, s), (r.id, s)
