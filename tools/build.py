"""Write every generated file from its source, or check that none has drifted.

    python tools/build.py           # write RULES.md, the skill's copies, R's gold set; zip the skill
    python tools/build.py --check   # exit 1 if any generated file differs from its source

Generated, and committed so that each can be used straight from the repository:
- RULES.md and skills/kanones/references/RULES.md, from src/kanones/rules.py
- skills/kanones/scripts/kanones/, a copy of src/kanones/
- r/kanones/inst/extdata/gold.csv and gold_measures.csv, copies of the gold sets in tests/data/
- r/kanones/inst/extdata/standards.csv and units.csv, copies of src/kanones/measures/*.csv
"""

from __future__ import annotations

import argparse
import filecmp
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kanones import DEFAULT, __version__  # noqa: E402
from kanones.rules import MEASURE_RULES, RULES, Rule  # noqa: E402

SRC = ROOT / "src" / "kanones"
SKILL = ROOT / "skills" / "kanones"
BUNDLED = SKILL / "scripts" / "kanones"
EXTDATA = ROOT / "r" / "kanones" / "inst" / "extdata"
COPIES = [
    (ROOT / "tests" / "data" / "gold.csv", EXTDATA / "gold.csv"),
    (ROOT / "tests" / "data" / "gold_measures.csv", EXTDATA / "gold_measures.csv"),
    (SRC / "measures" / "standards.csv", EXTDATA / "standards.csv"),
    (SRC / "measures" / "units.csv", EXTDATA / "units.csv"),
]
PATTERNS = ("*.py", "*.csv")


def _files(root: Path) -> set[str]:
    return {
        str(p.relative_to(root)) for pat in PATTERNS for p in root.rglob(pat) if "__pycache__" not in p.parts
    }


RULES_MD = (ROOT / "RULES.md", SKILL / "references" / "RULES.md")


def _section(title: str, intro: list[str], rules: tuple[Rule, ...]) -> list[str]:
    out = [f"## {title}", "", *intro, "", "| Rule | Reads | Settings |", "| --- | --- | --- |"]
    out += [f"| {r.id} | {r.title} | {', '.join(r.settings) or '-'} |" for r in rules]
    out.append("")
    for r in rules:
        out += [f"### {r.id} {r.title}", "", r.reads, ""]
        if r.settings:
            out += [f"Settings: {', '.join(f'`{s}`' for s in r.settings)}.", ""]
        out += ["| Written | Read as |", "| --- | --- |", *(f"| {t} | {w} |" for t, w in r.examples), ""]
    return out


def rules_md() -> str:
    """Return the rulebook as Markdown."""
    out = [
        f"# The Kanones rulebook (version {__version__})",
        "",
        "Every reading names the rules it used, and each example below is a test.",
        "",
        "Defaults of the settings: " + DEFAULT.describe().replace("; ", ", ") + ".",
        "",
    ]
    out += _section(
        "Dates (T01\u2013T16)",
        [
            "Ranges are inclusive and in historical years (-350 is 350 BC; there is no year 0).",
        ],
        RULES,
    )
    out += _section(
        "Measures (M01\u2013M12)",
        [
            "Every value is a range in metres, square metres, litres or grams: the quantity times the",
            "unit's exact factor times the low and the high modern value of its standard's base unit.",
            "The modern values are in `standards.csv`, each with its source; a project may give its own.",
        ],
        MEASURE_RULES,
    )
    return "\n".join(out).rstrip("\n") + "\n"


def drift() -> list[str]:
    """Return the generated files that differ from their sources."""
    out = [str(p.relative_to(ROOT)) for p in RULES_MD if not p.exists() or p.read_text("utf-8") != rules_md()]
    want = _files(SRC)
    have = _files(BUNDLED) if BUNDLED.exists() else set()
    out += [f"skills/kanones/scripts/kanones/{n}" for n in sorted(want ^ have)]
    out += [
        f"skills/kanones/scripts/kanones/{n}"
        for n in sorted(want & have)
        if not filecmp.cmp(SRC / n, BUNDLED / n, shallow=False)
    ]
    for src, dst in COPIES:
        if not dst.exists() or not filecmp.cmp(src, dst, shallow=False):
            out.append(str(dst.relative_to(ROOT)))
    return out


def write(dist: Path) -> Path:
    """Write every generated file and the skill's zip; return the zip's path."""
    for p in RULES_MD:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(rules_md(), encoding="utf-8")
    if BUNDLED.exists():
        shutil.rmtree(BUNDLED)
    BUNDLED.mkdir(parents=True)
    for name in sorted(_files(SRC)):
        target = BUNDLED / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SRC / name, target)
    EXTDATA.mkdir(parents=True, exist_ok=True)
    for src, dst in COPIES:
        shutil.copy2(src, dst)
    dist.mkdir(parents=True, exist_ok=True)
    out = dist / "kanones.skill"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(SKILL.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                z.write(p, Path("kanones") / p.relative_to(SKILL))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--check", action="store_true", help="only check that the generated files match their sources"
    )
    ap.add_argument("--dist", type=Path, default=ROOT / "dist")
    a = ap.parse_args()
    if a.check:
        bad = drift()
        for name in bad:
            print(f"out of date: {name}  (run python tools/build.py)")
        return 1 if bad else 0
    print(f"wrote {write(a.dist).relative_to(ROOT)} and the generated files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
