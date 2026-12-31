"""Write every generated file from its source, or check that none has drifted.

    python tools/build.py           # write RULES.md, the skill's copies, R's gold set; zip the skill
    python tools/build.py --check   # exit 1 if any generated file differs from its source

Generated, and committed so that each can be used straight from the repository:
- RULES.md and skills/terminus/references/RULES.md, from src/terminus/rules.py
- skills/terminus/scripts/terminus/, a copy of src/terminus/
- r/terminus/inst/extdata/gold.csv, a copy of tests/data/gold.csv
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

from terminus import DEFAULT, __version__  # noqa: E402
from terminus.rules import RULES  # noqa: E402

SRC = ROOT / "src" / "terminus"
SKILL = ROOT / "skills" / "terminus"
BUNDLED = SKILL / "scripts" / "terminus"
GOLD, R_GOLD = ROOT / "tests" / "data" / "gold.csv", ROOT / "r" / "terminus" / "inst" / "extdata" / "gold.csv"
RULES_MD = (ROOT / "RULES.md", SKILL / "references" / "RULES.md")


def rules_md() -> str:
    """Return the rulebook as Markdown."""
    out = [
        f"# The Terminus rulebook (version {__version__})",
        "",
        "Every reading names the rules it used. Ranges are inclusive and in historical years",
        "(-350 is 350 BC; there is no year 0). Each example below is a test.",
        "",
        "Defaults of the settings: " + DEFAULT.describe().replace("; ", ", ") + ".",
        "",
        "| Rule | Reads | Settings |",
        "| --- | --- | --- |",
        *(f"| {r.id} | {r.title} | {', '.join(r.settings) or '-'} |" for r in RULES),
        "",
    ]
    for r in RULES:
        out += [f"## {r.id} {r.title}", "", r.reads, ""]
        if r.settings:
            out += [f"Settings: {', '.join(f'`{s}`' for s in r.settings)}.", ""]
        out += ["| Written | Read as |", "| --- | --- |", *(f"| {t} | {w} |" for t, w in r.examples), ""]
    return "\n".join(out)


def drift() -> list[str]:
    """Return the generated files that differ from their sources."""
    out = [str(p.relative_to(ROOT)) for p in RULES_MD if not p.exists() or p.read_text("utf-8") != rules_md()]
    want = {p.name for p in SRC.glob("*.py")}
    have = {p.name for p in BUNDLED.glob("*.py")} if BUNDLED.exists() else set()
    out += [f"skills/terminus/scripts/terminus/{n}" for n in sorted(want ^ have)]
    out += [
        f"skills/terminus/scripts/terminus/{n}"
        for n in sorted(want & have)
        if not filecmp.cmp(SRC / n, BUNDLED / n, shallow=False)
    ]
    if not R_GOLD.exists() or not filecmp.cmp(GOLD, R_GOLD, shallow=False):
        out.append(str(R_GOLD.relative_to(ROOT)))
    return out


def write(dist: Path) -> Path:
    """Write every generated file and the skill's zip; return the zip's path."""
    for p in RULES_MD:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(rules_md(), encoding="utf-8")
    if BUNDLED.exists():
        shutil.rmtree(BUNDLED)
    BUNDLED.mkdir(parents=True)
    for p in sorted(SRC.glob("*.py")):
        shutil.copy2(p, BUNDLED / p.name)
    R_GOLD.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(GOLD, R_GOLD)
    dist.mkdir(parents=True, exist_ok=True)
    out = dist / "terminus.skill"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(SKILL.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                z.write(p, Path("terminus") / p.relative_to(SKILL))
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
