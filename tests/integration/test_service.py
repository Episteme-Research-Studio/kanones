"""The local service that OpenRefine calls with "Add column by fetching URLs"."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterator

import pytest

from kanones import settings_from
from kanones.service import make_server


@pytest.fixture
def base() -> Iterator[str]:
    server = make_server(port=0, settings=settings_from({"circa_years": 10}))
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    host, port = server.server_address[:2]
    yield f"http://{host!s}:{port}"
    server.shutdown()
    server.server_close()


def get(url: str) -> tuple[int, dict[str, object]]:
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        with e:
            return e.code, json.loads(e.read().decode("utf-8"))


def test_binds_to_localhost_only(base: str) -> None:
    assert base.startswith("http://127.0.0.1:")


def test_read(base: str) -> None:
    code, body = get(f"{base}/date?text={urllib.parse.quote('c. 350 BC')}")
    assert code == 200
    assert (body["start"], body["end"], body["label"]) == (-360, -340, "360–340 BC")
    assert body["rules"] == "T01 T03"
    assert body["edtf"] == "-0359/-0339"


def test_read_ambiguous_lists_readings(base: str) -> None:
    _, body = get(f"{base}/date?text={urllib.parse.quote('4th c.')}")
    assert body["status"] == "ambiguous"
    assert body["readings"] == "400–301 BC | AD 301–400"
    assert (body["start"], body["end"]) == (None, None)


def test_fields_are_the_csv_columns(base: str) -> None:
    from kanones import COLUMNS

    _, body = get(f"{base}/date?text=350")
    assert list(body) == ["text", *COLUMNS]


def test_info(base: str) -> None:
    code, body = get(f"{base}/")
    assert code == 200
    assert body["service"] == "kanones"
    assert "circa_years = 10" in str(body["settings"])


def test_measure(base: str) -> None:
    code, body = get(f"{base}/measure?text={urllib.parse.quote('3 Attic stades')}")
    assert code == 200
    assert (body["low"], body["unit"], body["label"], body["rules"]) == (
        pytest.approx(529.2),
        "m",
        "529.2–532.8 m",
        "M01 M03 M09",
    )
    from kanones.measures.read import COLUMNS as M

    assert list(body) == ["text", *M]


def test_missing_text_and_unknown_path(base: str) -> None:
    assert get(f"{base}/date")[0] == 400
    assert get(f"{base}/measure")[0] == 400
    assert get(f"{base}/nothing")[0] == 404
