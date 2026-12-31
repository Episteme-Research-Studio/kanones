"""End-to-end test in a real OpenRefine: the date column of the gold set, read through the service.

It does what a user does: starts ``terminus serve``, creates an OpenRefine project from
the gold set, adds a column by fetching ``/read?text=...`` for each date, parses the label
and status out of the JSON with GREL, exports the project, and compares every row with
the gold set. It starts OpenRefine (headless) and the service, and stops both at the end.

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

GOLD = Path(__file__).resolve().parents[1] / "data" / "gold.csv"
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--refine", required=True, help="unpacked OpenRefine directory (with the 'refine' script)"
    )
    ap.add_argument("--refine-port", type=int, default=3334)
    ap.add_argument("--service-port", type=int, default=8732)
    a = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="tm-openrefine-"))
    with GOLD.open(encoding="utf-8", newline="") as fh:
        gold = list(csv.DictReader(fh))
    dates = tmp / "dates.csv"
    with dates.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["n", "date"])
        w.writerows([i, r["text"]] for i, r in enumerate(gold))
    service = f"http://127.0.0.1:{a.service_port}"
    refine = f"http://127.0.0.1:{a.refine_port}"
    env = {k: v for k, v in os.environ.items() if k != "JAVA_TOOL_OPTIONS"}
    env["REFINE_MIN_MEMORY"] = env["REFINE_MEMORY"] = "1200M"
    procs = [
        subprocess.Popen(
            [sys.executable, "-m", "terminus.cli", "serve", "--port", str(a.service_port)],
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
        print(f"OpenRefine {version} up in {time.time() - t0:.0f} s; Terminus at {service}")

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
        body, ctype = multipart(
            {"project-name": "terminus-e2e", "format": "text/line-based/*sv", "options": opts},
            "project-file",
            dates,
        )
        req = urllib.request.Request(
            f"{refine}/command/core/create-project-from-upload?csrf_token={token()}",
            data=body,
            headers={"Content-Type": ctype},
        )
        with NO_PROXY.open(req, timeout=60) as r:
            project = urllib.parse.parse_qs(urllib.parse.urlparse(r.url).query)["project"][0]
        print(f"project {project}: {len(gold)} dates")

        t1 = time.time()
        post(
            "add-column-by-fetching-urls",
            project,
            {
                "baseColumnName": "date",
                "newColumnName": "terminus",
                "columnInsertIndex": "2",
                "urlExpression": f'grel:"{service}/read?text=" + escape(value, "url")',
                "onError": "store-error",
                "delay": "0",
                "cacheResponses": "true",
                "httpHeaders": "[]",
            },
        )
        idle(project)
        print(f"fetched {len(gold)} readings in {time.time() - t1:.0f} s")
        for name, field in (("label", "label"), ("status", "status"), ("start", "start"), ("rules", "rules")):
            expr = f'grel:with(value.parseJson()["{field}"], x, if(isNull(x), "", x.toString()))'
            post(
                "add-column",
                project,
                {
                    "baseColumnName": "terminus",
                    "newColumnName": name,
                    "columnInsertIndex": "3",
                    "expression": expr,
                    "onError": "set-to-blank",
                },
            )
            idle(project)

        exported = http(
            f"{refine}/command/core/export-rows/terminus.csv?csrf_token={token()}",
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
            print(exported[:600])
            print(f"exported {len(got)} rows, expected {len(gold)}")
            return 1
        bad = 0
        for g, row in zip(gold, got, strict=True):
            want = (g["status"], g["label"], g["start"], g["rules"])
            have = (row["status"], row["label"], row["start"], row["rules"])
            if want != have:
                bad += 1
                print(f"  MISMATCH {g['text']!r}: want {want}, OpenRefine has {have}")
        print(
            f"\n{len(got)} rows through OpenRefine {version}: "
            f"{len(got) - bad} as the gold set says, {bad} not"
        )
        return 0 if bad == 0 and len(got) == len(gold) else 1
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
