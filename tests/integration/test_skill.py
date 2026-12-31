"""The agent skill and the generated files: valid, in step with src/, and working."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from terminus import __version__

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "terminus"
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402


def frontmatter() -> dict[str, str]:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md must start with YAML frontmatter"
    out: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if line and not line.startswith(" "):
            k, _, v = line.partition(":")
            out[k.strip()] = v.strip()
    return out


def test_frontmatter_follows_the_agent_skills_specification() -> None:
    fm = frontmatter()
    assert set(fm) <= {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fm["name"])
    assert fm["name"] == SKILL.name
    assert 0 < len(fm["description"]) <= 1024
    assert 0 < len(fm["compatibility"]) <= 500


def test_versions_agree_everywhere() -> None:
    assert f'version: "{__version__}"' in (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert f"Version: {__version__}\n" in (ROOT / "r" / "terminus" / "DESCRIPTION").read_text(
        encoding="utf-8"
    )
    assert f"version: {__version__}\n" in (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert f"## [{__version__}]" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_referenced_files_exist() -> None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    for ref in re.findall(r"\]\(([^)#]+)\)", text):
        if not ref.startswith("http"):
            assert (SKILL / ref).exists(), ref


def test_generated_files_are_current() -> None:
    assert build.drift() == []


def test_the_bundled_command_line_runs_on_its_own(tmp_path: Path) -> None:
    out = subprocess.run(
        [sys.executable, "-I", str(SKILL / "scripts" / "tm.py"), "parse", "366/5"],
        capture_output=True,
        text=True,
        check=True,
        encoding="utf-8",
        cwd=tmp_path,
    )
    assert "366–365 BC" in out.stdout


def test_the_zip_holds_the_skill(tmp_path: Path) -> None:
    z = build.write(tmp_path)
    names = set(zipfile.ZipFile(z).namelist())
    assert {"terminus/SKILL.md", "terminus/scripts/tm.py", "terminus/references/RULES.md"} <= names
    assert not any("__pycache__" in n for n in names)


@pytest.mark.skipif(shutil.which("skills-ref") is None, reason="skills-ref not installed")
def test_skills_ref_validates() -> None:
    subprocess.run(["skills-ref", "validate", str(SKILL)], check=True)
