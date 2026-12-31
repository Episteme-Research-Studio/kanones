"""The command line: kanones parse | read | rules | explain | serve."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .errors import InputError
from .dates.read import read_all
from .rules import BY_ID, RULES
from .service import PORT, make_server
from .settings import DEFAULT, Settings, load_settings
from .table import date_table
from .dates.weights import load_slices


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


def _settings(path: str | None) -> Settings:
    return load_settings(path) if path else DEFAULT


def _parse(a: argparse.Namespace) -> int:
    results = read_all(a.text, _settings(a.settings))
    if a.json:
        print(json.dumps([d.as_dict() for d in results], ensure_ascii=False, indent=2))
        return 0
    for d in results:
        shown = d.label if d.status == "read" else d.status
        print(f"{d.text}  ->  {shown}  [{' '.join(d.rules)}]")
        if d.reason:
            print(f"    {d.reason}")
    return 0


def _read(a: argparse.Namespace) -> int:
    src = Path(a.file)
    if not src.exists():
        raise InputError(f"no such file: {src}")
    out = Path(a.out) if a.out else src.with_name(f"{src.stem}.dated.csv")
    slices = load_slices(a.slices) if a.slices else None
    counts = date_table(src, out, a.column, _settings(a.settings), slices)
    total = sum(counts.values())
    print(f"{total} rows: " + ", ".join(f"{n} {s}" for s, n in counts.items()))
    print(f"written to {out}")
    return 0


def _rules(_a: argparse.Namespace) -> int:
    for r in RULES:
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
    print(f"Kanones is reading dates at http://127.0.0.1:{a.port}/read?text=...  (Ctrl-C to stop)")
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
        prog="kanones", description="Read dates as scholars write them into year ranges."
    )
    p.add_argument("--version", action="version", version=f"kanones {__version__}")
    sub = p.add_subparsers(dest="command")

    sp = sub.add_parser("parse", help="read date expressions given on the command line")
    sp.add_argument("text", nargs="+")
    sp.add_argument("--settings", help="a kanones.toml file")
    sp.add_argument("--json", action="store_true", help="print the readings as JSON")
    sp.set_defaults(run=_parse)

    sr = sub.add_parser("read", help="read the date column of a CSV and write it with new columns")
    sr.add_argument("file")
    sr.add_argument("--column", required=True, help="the column holding the dates")
    sr.add_argument("--out", help="where to write (default: <file>.dated.csv)")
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
