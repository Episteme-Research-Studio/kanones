"""End-to-end test in a real OpenRefine: both gold sets, read through the service.

It does what a user does: starts ``kanones serve``, creates one OpenRefine project from
the dates gold set and one from the measures gold set, adds a column by fetching
``/date?text=...`` or ``/measure?text=...`` for each row, parses the fields out of the
JSON with GREL, exports each project, and compares every row with its gold set. It starts
OpenRefine (headless) and the service, and stops both at the end.

    python tests/openrefine/run_openrefine.py --refine /path/to/openrefine-3.10.1

Exit status 0 if every row comes back as the gold set says; 1 otherwise.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
GOLD = DATA / "gold.csv"
GOLD_MEASURES = DATA / "gold_measures.csv"
NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http(url: str, data: bytes | None = None, headers: dict[str, str] | None = None) -> bytes:
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with NO_PROXY.open(req, timeout=120) as r:
        body: bytes = r.read()
        return body


def wait(url: str, seconds: int) -> None:
    end = time.time() + seconds
    while time.time() < end:
        try:
            http(url)
            return
        except OSError:
            time.sleep(1)
    raise SystemExit(f"{url} did not answer within {seconds} s")


def multipart(fields: dict[str, str], file_field: str, path: Path) -> tuple[bytes, str]:
    b = uuid.uuid4().hex
    out = [
        f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, v in fields.items()
    ]
    out.append(
        f'--{b}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{path.name}"\r\n'
        "Content-Type: text/csv\r\n\r\n".encode()
        + path.read_bytes()
        + b"\r\n"
    )
    out.append(f"--{b}--\r\n".encode())
    return b"".join(out), f"multipart/form-data; boundary={b}"


def same(field: str, value: str) -> str:
    """Bring a number to six significant figures, so JSON and the gold set compare alike."""
    if field in ("low", "high") and value:
        return f"{float(value):.6g}"
    return value


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--refine", required=True, help="unpacked OpenRefine directory (with the 'refine' script)"
    )
    ap.add_argument("--refine-port", type=int, default=3334)
    ap.add_argument("--service-port", type=int, default=8732)
    a = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="tm-openrefine-"))
    service = f"http://127.0.0.1:{a.service_port}"
    refine = f"http://127.0.0.1:{a.refine_port}"
    env = {k: v for k, v in os.environ.items() if k != "JAVA_TOOL_OPTIONS"}
    env["REFINE_MIN_MEMORY"] = env["REFINE_MEMORY"] = "1200M"
    procs = [
        subprocess.Popen(
            [sys.executable, "-m", "kanones.cli", "serve", "--port", str(a.service_port)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ),
        subprocess.Popen(
            [
                str(Path(a.refine) / "refine"),
                "-i",
                "127.0.0.1",
                "-p",
                str(a.refine_port),
                "-d",
                str(tmp / "workspace"),
                "-x",
                "refine.headless=true",
            ],
            stdout=(tmp / "refine.log").open("w"),
            stderr=subprocess.STDOUT,
            env=env,
        ),
    ]
    try:
        wait(service + "/", 30)
        t0 = time.time()
        wait(refine + "/command/core/get-version", 180)
        version = json.loads(http(refine + "/command/core/get-version"))["version"]
        print(f"OpenRefine {version} up in {time.time() - t0:.0f} s; Kanones at {service}")

        def token() -> str:
            return str(json.loads(http(refine + "/command/core/get-csrf-token"))["token"])

        def post(command: str, project: str, fields: dict[str, str]) -> dict[str, object]:
            form = urllib.parse.urlencode(
                {**fields, "engine": json.dumps({"facets": [], "mode": "row-based"})}
            ).encode()
            out: dict[str, object] = json.loads(
                http(
                    f"{refine}/command/core/{command}?project={project}&csrf_token={token()}",
                    form,
                    {"Content-Type": "application/x-www-form-urlencoded"},
                )
            )
            if out.get("code") not in ("ok", "pending"):
                raise SystemExit(f"OpenRefine refused {command}: {out}")
            return out

        def idle(project: str) -> None:
            for _ in range(600):
                if not json.loads(http(f"{refine}/command/core/get-processes?project={project}"))[
                    "processes"
                ]:
                    return
                time.sleep(0.5)
            raise SystemExit("OpenRefine did not finish")

        opts = json.dumps(
            {
                "separator": ",",
                "headerLines": 1,
                "guessCellValueTypes": False,
                "processQuotes": True,
                "encoding": "UTF-8",
                "storeBlankCellsAsNulls": False,
            }
        )

        def check(gold_path: Path, endpoint: str, fields: tuple[str, ...]) -> bool:
            with gold_path.open(encoding="utf-8", newline="") as fh:
                gold = list(csv.DictReader(fh))
            src = tmp / f"{endpoint}.csv"
            with src.open("w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow(["n", "text"])
                w.writerows([i, r["text"]] for i, r in enumerate(gold))
            body, ctype = multipart(
                {"project-name": f"kanones-{endpoint}", "format": "text/line-based/*sv", "options": opts},
                "project-file",
                src,
            )
            req = urllib.request.Request(
                f"{refine}/command/core/create-project-from-upload?csrf_token={token()}",
                data=body,
                headers={"Content-Type": ctype},
            )
            with NO_PROXY.open(req, timeout=60) as r:
                project = urllib.parse.parse_qs(urllib.parse.urlparse(r.url).query)["project"][0]
            t1 = time.time()
            post(
                "add-column-by-fetching-urls",
                project,
                {
                    "baseColumnName": "text",
                    "newColumnName": "kanones",
                    "columnInsertIndex": "2",
                    "urlExpression": f'grel:"{service}/{endpoint}?text=" + escape(value, "url")',
                    "onError": "store-error",
                    "delay": "0",
                    "cacheResponses": "true",
                    "httpHeaders": "[]",
                },
            )
            idle(project)
            print(f"/{endpoint}: fetched {len(gold)} readings in {time.time() - t1:.0f} s")
            for field in fields:
                post(
                    "add-column",
                    project,
                    {
                        "baseColumnName": "kanones",
                        "newColumnName": f"kn_{field}",
                        "columnInsertIndex": "3",
                        "expression": f'grel:with(value.parseJson()["{field}"], x, '
                        'if(isNull(x), "", x.toString()))',
                        "onError": "set-to-blank",
                    },
                )
                idle(project)
            exported = http(
                f"{refine}/command/core/export-rows/kanones.csv?csrf_token={token()}",
                urllib.parse.urlencode(
                    {
                        "project": project,
                        "format": "csv",
                        "engine": json.dumps({"facets": [], "mode": "row-based"}),
                    }
                ).encode(),
                {"Content-Type": "application/x-www-form-urlencoded"},
            ).decode("utf-8")
            got = list(csv.DictReader(io.StringIO(exported)))
            if len(got) != len(gold):
                print(f"exported {len(got)} rows, expected {len(gold)}")
                return False
            bad = 0
            for g, row in zip(gold, got, strict=True):
                want = tuple(same(f, g[f]) for f in fields)
                have = tuple(same(f, row[f"kn_{f}"]) for f in fields)
                if want != have:
                    bad += 1
                    print(f"  MISMATCH {g['text']!r}: want {want}, OpenRefine has {have}")
            print(
                f"/{endpoint}: {len(got)} rows through OpenRefine {version}: "
                f"{len(got) - bad} as the gold set says, {bad} not"
            )
            return bad == 0

        ok = check(GOLD, "date", ("status", "label", "start", "rules"))
        ok = (
            check(GOLD_MEASURES, "measure", ("status", "low", "high", "unit", "system", "dimension", "rules"))
            and ok
        )
        return 0 if ok else 1
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                p.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
