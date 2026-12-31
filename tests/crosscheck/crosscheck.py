"""Compare the Python and R versions of Kanones on the same dates. Exit 1 on any difference.

Every column is compared, the reason included, on the gold set and on N generated
expressions (default 3,000), under the default settings and three others. Needs Rscript
and the R package installed.

    python tests/crosscheck/crosscheck.py [N]
"""

from __future__ import annotations

import csv
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from kanones import COLUMNS, read_all, read_measures, settings_from
from kanones.measures.read import COLUMNS as MEASURE_COLUMNS

HERE = Path(__file__).parent
GOLD = HERE.parent / "data" / "gold.csv"
GOLD_MEASURES = HERE.parent / "data" / "gold_measures.csv"

SETTINGS: dict[str, dict[str, object]] = {
    "default": {},
    "quarters, c. 10, BC": {"parts": "quarters", "circa_years": 10, "default_era": "BC"},
    "astronomical, exclusive": {"signed_numbers": "astronomical", "open_inclusive": False},
    "split none, AD": {"split_year": "none", "default_era": "AD"},
}


def r_call(settings: dict[str, object]) -> str:
    def val(v: object) -> str:
        if isinstance(v, bool):
            return "TRUE" if v else "FALSE"
        return f'"{v}"' if isinstance(v, str) else str(v)

    return "kn_settings(" + ", ".join(f"{k} = {val(v)}" for k, v in settings.items()) + ")"


def generate(n: int, seed: int = 2027) -> list[str]:
    rnd = random.Random(seed)
    era_bc = ["BC", "B.C.", "BCE", "bc", ""]
    era_ad = ["AD", "A.D.", "CE", ""]
    ords = ["1st", "2nd", "3rd", "4th", "5th", "8th", "10th", "fourth", "first", "21st", "0th"]
    cent = ["c.", "c", "cent.", "century", "centuries"]

    def era() -> tuple[str, bool]:
        return (rnd.choice(era_bc), True) if rnd.random() < 0.7 else (rnd.choice(era_ad), False)

    def year() -> str:
        y = rnd.choice([rnd.randint(1, 999), rnd.randint(0, 99), rnd.randint(1, 20000)])
        e, bc = era()
        return f"{y} {e}" if bc or not e else f"{e} {y}"

    def piece() -> str:
        k = rnd.randrange(9)
        e, _ = era()
        if k == 0:
            return year()
        if k == 1:
            return f"{rnd.choice(['c.', 'ca.', 'circa', 'about'])} {year()}"
        if k == 2:
            return f"{rnd.randint(0, 99) * 10}s {e}"
        if k == 3:
            part = rnd.choice(
                [
                    "",
                    "early ",
                    "mid-",
                    "late ",
                    "middle of the ",
                    "first half of the ",
                    "2nd half of the ",
                    "3rd quarter of the ",
                    "last quarter of the ",
                ]
            )
            return f"{part}{rnd.choice(ords)} {rnd.choice(cent)} {e}"
        if k == 4:
            y = rnd.randint(2, 800)
            nxt = y - 1 if rnd.random() < 0.8 else y + 1
            return f"{y}/{str(nxt)[-rnd.randint(1, len(str(nxt))) :]} {e}"
        if k == 5:
            return f"Ol. {rnd.randint(0, 300)}" + (f".{rnd.randint(0, 5)}" if rnd.random() < 0.6 else "")
        if k == 6:
            return rnd.choice(
                [
                    "Classical",
                    "Late Classical",
                    "Hellenistic period",
                    "Augustan",
                    "Severan era",
                    "Archaic",
                    "Hekatomnid",
                    "Bronze Age",
                ]
            )
        if k == 7:
            return f"-{rnd.randint(0, 3000)}"
        return rnd.choice(["?", "sometime", "4th c. BC AD", "c. 4th century", "(350 BC)"])

    out: list[str] = []
    for _ in range(n):
        k = rnd.random()
        if k < 0.5:
            s = piece()
        elif k < 0.8:
            s = f"{piece()}{rnd.choice(['–', '-', ' - ', ' to ', '—'])}{piece()}"
        else:
            word = rnd.choice(["after", "before", "post", "ante", "not before", "not after", "t.p.q."])
            s = f"{word} {piece()}"
        if rnd.random() < 0.1:
            s += "?"
        if rnd.random() < 0.1:
            s = s.upper()
        out.append(s)
    return out


MEASURE_SETTINGS: dict[str, dict[str, object]] = {
    "default": {},
    "Attic, Attic, Aeginetan, c. 5%": {
        "length_system": "attic",
        "volume_system": "attic",
        "weight_system": "aeginetan",
        "circa_percent": 5,
    },
    "Roman everywhere": {"length_system": "roman", "volume_system": "roman", "weight_system": "roman"},
}


def generate_measures(n: int, seed: int = 2027) -> list[str]:
    rnd = random.Random(seed)
    units = [
        "stades",
        "stadia",
        "stadion",
        "feet",
        "foot",
        "pous",
        "dactyls",
        "palms",
        "cubits",
        "fathoms",
        "plethra",
        "parasangs",
        "pedes",
        "pes",
        "digiti",
        "passus",
        "m.p.",
        "miles",
        "leugae",
        "actus",
        "iugera",
        "iugerum",
        "heredia",
        "sextarii",
        "congius",
        "modii",
        "amphora",
        "kotylai",
        "choes",
        "medimnoi",
        "metretes",
        "drachms",
        "drachmas",
        "obols",
        "minas",
        "talents",
        "stater",
        "tetradrachms",
        "librae",
        "uncia",
        "unciae",
        "semis",
        "scripulum",
        "square feet",
        "bananas",
        "pes quadratus",
    ]
    systems = [
        "Attic",
        "Doric",
        "Samian",
        "Olympic",
        "Roman",
        "Aeginetan",
        "Corinthian",
        "Chian",
        "Rhodian",
        "Ionic",
        "",
        "",
        "",
        "",
    ]

    def qty() -> str:
        return rnd.choice(
            [
                str(rnd.randint(0, 40)),
                f"{rnd.randint(1, 9)}.{rnd.randint(0, 9)}",
                "1/2",
                "1 1/2",
                "½",
                "2½",
                "a",
                "an",
                "half a",
                "three",
                "twelve",
                "3,000",
                "0/0",
                "",
            ]
        )

    def term() -> str:
        sysw = rnd.choice(systems)
        return " ".join(x for x in (qty(), sysw, rnd.choice(units)) if x)

    with (HERE.parents[1] / "src" / "kanones" / "measures" / "units.csv").open(encoding="utf-8") as fh:
        table = list(csv.DictReader(fh))
    names = {
        "attic": "Attic",
        "doric": "Doric",
        "samian": "Samian",
        "olympic": "Olympic",
        "roman": "Roman",
        "aeginetan": "Aeginetan",
        "corinthian": "Corinthian",
        "chian": "Chian",
    }

    def coherent() -> str:
        row = rnd.choice(table)
        system = rnd.choice(row["systems"].split(" "))
        word = rnd.choice(row["names"].split("|"))
        q = rnd.choice(
            [str(rnd.randint(1, 40)), "1/2", "1 1/2", "a", "three", "2½", f"{rnd.randint(1, 9)}.5"]
        )
        named = names[system] if rnd.random() < 0.6 else ""
        first = " ".join(x for x in (q, named, word) if x)
        k = rnd.random()
        if k < 0.2:
            return f"{rnd.randint(1, 3)}–{rnd.randint(4, 40)} {named} {word}".replace("  ", " ")
        if k < 0.35:
            other = rnd.choice(
                [r for r in table if r["dimension"] == row["dimension"] and system in r["systems"]]
            )
            return f"{first} {rnd.randint(1, 12)} {rnd.choice(other['names'].split('|'))}"
        return first

    out: list[str] = []
    for _ in range(n):
        k = rnd.random()
        if k < 0.6:
            s = coherent()
        elif k < 0.75:
            s = term()
        elif k < 0.85:
            s = f"{term()} {rnd.choice(['', 'and '])}{term()}"
        elif k < 0.95:
            s = f"{rnd.randint(1, 30)}{rnd.choice(['–', '-', ' to '])}{term()}"
        else:
            s = f"{term()} - {term()}"
        if rnd.random() < 0.15:
            s = f"{rnd.choice(['c.', 'ca.', 'about', 'circa'])} {s}"
        if rnd.random() < 0.1:
            s += rnd.choice(["?", ", " + rnd.choice(systems) + " standard", " of silver"])
        if rnd.random() < 0.1:
            s = s.upper()
        out.append(s)
    return out


def python_measure_rows(texts: list[str], settings: dict[str, object]) -> list[list[str]]:
    return [[m.text, *m.as_row("x").values()] for m in read_measures(texts, settings_from(settings))]


def r_measure_rows(texts: list[str], settings: dict[str, object], tmp: Path) -> list[list[str]]:
    src, dst = tmp / "m_in.txt", tmp / "m_out.csv"
    src.write_text("\n".join(texts) + "\n", encoding="utf-8")
    code = (
        "suppressMessages(library(kanones)); "
        f'x <- readLines("{src.as_posix()}", encoding = "UTF-8"); r <- kn_measures(x, {r_call(settings)}); '
        "g6 <- function(v) ifelse(is.na(v), '', sprintf('%.6g', v)); "
        "r$low <- g6(r$low); r$high <- g6(r$high); "
        "r$approximate <- ifelse(r$approximate, 'true', 'false'); "
        "r$uncertain <- ifelse(r$uncertain, 'true', 'false'); "
        f'write.csv(r, "{dst.as_posix()}", row.names = FALSE, fileEncoding = "UTF-8")'
    )
    subprocess.run(["Rscript", "-e", code], check=True, env={**os.environ, "LANG": "en_US.UTF-8"})
    with dst.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == ["text", *MEASURE_COLUMNS], rows[0]
    return rows[1:]


def python_rows(texts: list[str], settings: dict[str, object]) -> list[list[str]]:
    return [[d.text, *d.as_row("x").values()] for d in read_all(texts, settings_from(settings))]


def r_rows(texts: list[str], settings: dict[str, object], tmp: Path) -> list[list[str]]:
    src, dst = tmp / "in.txt", tmp / "out.csv"
    src.write_text("\n".join(texts) + "\n", encoding="utf-8")
    code = (
        "suppressMessages(library(kanones)); "
        f'x <- readLines("{src.as_posix()}", encoding = "UTF-8"); r <- kn_dates(x, {r_call(settings)}); '
        "num <- function(v) ifelse(is.na(v), '', vapply(v, function(y) if (is.na(y)) '' else "
        "formatC(y, format = 'd', big.mark = ''), character(1))); "
        "r$start <- num(r$start); r$end <- num(r$end); "
        "r$approximate <- ifelse(r$approximate, 'true', 'false'); "
        "r$uncertain <- ifelse(r$uncertain, 'true', 'false'); "
        f'write.csv(r, "{dst.as_posix()}", row.names = FALSE, fileEncoding = "UTF-8")'
    )
    subprocess.run(["Rscript", "-e", code], check=True, env={**os.environ, "LANG": "en_US.UTF-8"})
    with dst.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == ["text", *COLUMNS], rows[0]
    return rows[1:]


def main(n: int) -> int:
    with GOLD.open(encoding="utf-8", newline="") as fh:
        texts = [r["text"] for r in csv.DictReader(fh)] + generate(n)
    tmp = Path(tempfile.mkdtemp(prefix="tm-crosscheck-"))
    ok = True
    for label, settings in SETTINGS.items():
        py, rr = python_rows(texts, settings), r_rows(texts, settings, tmp)
        diff = [(a, b) for a, b in zip(py, rr, strict=False) if a != b]
        good = len(py) == len(rr) and not diff
        statuses = {
            s: sum(1 for row in py if row[1] == s) for s in ("read", "ambiguous", "unreadable", "empty")
        }
        print(
            f"{label}: {len(py)} dates, {len(diff)} differences  {statuses}" + ("" if good else "  <-- FAIL")
        )
        for a, b in diff[:3]:
            print("   py:", a, "\n   R: ", b)
        ok = ok and good
    with GOLD_MEASURES.open(encoding="utf-8", newline="") as fh:
        measures = [r["text"] for r in csv.DictReader(fh)] + generate_measures(n)
    for label, settings in MEASURE_SETTINGS.items():
        py, rr = python_measure_rows(measures, settings), r_measure_rows(measures, settings, tmp)
        diff = [(a, b) for a, b in zip(py, rr, strict=False) if a != b]
        good = len(py) == len(rr) and not diff
        statuses = {
            s: sum(1 for row in py if row[1] == s) for s in ("read", "ambiguous", "unreadable", "empty")
        }
        print(
            f"measures, {label}: {len(py)} expressions, {len(diff)} differences  {statuses}"
            + ("" if good else "  <-- FAIL")
        )
        for a, b in diff[:3]:
            print("   py:", a, "\n   R: ", b)
        ok = ok and good
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 3000))
