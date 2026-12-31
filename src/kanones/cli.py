"""The command line: kanones parse | read | rules | explain | serve."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .dates.read import Dating, read_all
from .dates.weights import load_slices
from .errors import InputError
from .measures.read import Measure, read_measures
from .rules import BY_ID, MEASURE_RULES, RULES
from .service import PORT, make_server
from .settings import DEFAULT, Settings, load_settings
from .table import annotate_table


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


def _settings(path: str | None) -> Settings:
    return load_settings(path) if path else DEFAULT


def _print(results: list[Dating] | list[Measure], as_json: bool) -> None:
    if as_json:
        print(json.dumps([r.as_flat() for r in results], ensure_ascii=False, indent=2))
        return
    for r in results:
        shown = r.label if r.status == "read" else r.status
        print(f"{r.text}  ->  {shown}  [{' '.join(r.rules)}]")
        if r.reason:
            print(f"    {r.reason}")


def _date(a: argparse.Namespace) -> int:
    _print(read_all(a.text, _settings(a.settings)), a.json)
    return 0


def _measure(a: argparse.Namespace) -> int:
    _print(read_measures(a.text, _settings(a.settings)), a.json)
    return 0


def _read(a: argparse.Namespace) -> int:
    src = Path(a.file)
    if not src.exists():
        raise InputError(f"no such file: {src}")
    out = Path(a.out) if a.out else src.with_name(f"{src.stem}.kanones.csv")
    slices = load_slices(a.slices) if a.slices else None
    counts = annotate_table(
        src, out, dates=a.date or [], measures=a.measure or [], settings=_settings(a.settings), slices=slices
    )
    for column, c in counts.items():
        print(f"{column}: {sum(c.values())} rows: " + ", ".join(f"{n} {s}" for s, n in c.items()))
    print(f"written to {out}")
    return 0


def _rules(_a: argparse.Namespace) -> int:
    print("Dates")
    for r in RULES:
        print(f"{r.id}  {r.title}")
    print("Measures")
    for r in MEASURE_RULES:
        print(f"{r.id}  {r.title}")
    return 0


def _explain(a: argparse.Namespace) -> int:
    rule = BY_ID.get(a.rule.upper())
    if rule is None:
        raise InputError(f"no rule {a.rule}; see kanones rules")
    print(f"{rule.id}  {rule.title}\n\n{rule.reads}")
    if rule.settings:
        print(f"\nSettings: {', '.join(rule.settings)}")
    print("\nExamples:")
    for text, want in rule.examples:
        print(f"  {text}  ->  {want}")
    return 0


def _serve(a: argparse.Namespace) -> int:  # pragma: no cover  (runs until stopped; tested via make_server)
    server = make_server(a.port, _settings(a.settings))
    print(
        f"Kanones is reading at http://127.0.0.1:{a.port}/date?text=... and /measure?text=... "
        "(Ctrl-C to stop)"
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def parser() -> argparse.ArgumentParser:
    """Return the argument parser."""
    p = argparse.ArgumentParser(
        prog="kanones", description="Read dates and measures as scholars write them into exact ranges."
    )
    p.add_argument("--version", action="version", version=f"kanones {__version__}")
    sub = p.add_subparsers(dest="command")

    for name, run, what in (("date", _date, "dates"), ("measure", _measure, "measures")):
        sp = sub.add_parser(name, help=f"read {what} given on the command line")
        sp.add_argument("text", nargs="+")
        sp.add_argument("--settings", help="a kanones.toml file")
        sp.add_argument("--json", action="store_true", help="print the readings as JSON")
        sp.set_defaults(run=run)

    sr = sub.add_parser("read", help="read date and measure columns of a CSV and write it with new columns")
    sr.add_argument("file")
    sr.add_argument("--date", action="append", metavar="COLUMN", help="a column of dates (repeatable)")
    sr.add_argument("--measure", action="append", metavar="COLUMN", help="a column of measures (repeatable)")
    sr.add_argument("--out", help="where to write (default: <file>.kanones.csv)")
    sr.add_argument("--settings", help="a kanones.toml file")
    sr.add_argument("--slices", help="a CSV of time slices (label,start,end) for aoristic weights")
    sr.set_defaults(run=_read)

    sub.add_parser("rules", help="list the rules").set_defaults(run=_rules)
    se = sub.add_parser("explain", help="explain one rule, with examples")
    se.add_argument("rule")
    se.set_defaults(run=_explain)

    sv = sub.add_parser("serve", help="serve readings to OpenRefine on 127.0.0.1")
    sv.add_argument("--port", type=int, default=PORT)
    sv.add_argument("--settings", help="a kanones.toml file")
    sv.set_defaults(run=_serve)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line; return the exit code (0 done, 1 a problem in the input, 2 usage)."""
    _utf8()
    p = parser()
    a = p.parse_args(argv)
    if not getattr(a, "run", None):
        p.print_help()
        return 2
    try:
        return int(a.run(a))
    except InputError as e:
        print(f"kanones: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
