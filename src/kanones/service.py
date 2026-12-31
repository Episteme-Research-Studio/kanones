"""A small local web service for OpenRefine's "Add column by fetching URLs".

    kanones serve                 # http://127.0.0.1:8732

In OpenRefine, on the date column: Edit column > Add column by fetching URLs, with the
expression ``"http://127.0.0.1:8732/date?text=" + escape(value, "url")`` (or ``/measure?text=``
for a column of measures). Then parse each
result with ``value.parseJson()["label"]``. The fields are the CSV columns: status,
start, end, label, edtf, approximate, uncertain, rules, reason, readings.

The service binds to 127.0.0.1 only, keeps no state and makes no network calls.
"""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import ClassVar
from urllib.parse import parse_qs, urlparse

from . import __version__
from .dates.read import reader
from .measures.read import measure_reader
from .settings import DEFAULT, Settings

PORT = 8732


class _Handler(BaseHTTPRequestHandler):
    settings: ClassVar[Settings] = DEFAULT
    server_version = f"kanones/{__version__}"

    def log_message(self, format: str, *args: object) -> None:
        """Stay quiet: OpenRefine fetches one URL per row."""

    def _send(self, status: HTTPStatus, body: object) -> None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        """Answer /date?text=... and /measure?text=... with a reading, and / with what the service is."""
        url = urlparse(self.path)
        if url.path in ("", "/"):
            self._send(
                HTTPStatus.OK,
                {
                    "service": "kanones",
                    "version": __version__,
                    "settings": self.settings.describe(),
                    "read": "/date?text=... or /measure?text=...",
                },
            )
            return
        if url.path not in ("/date", "/measure"):
            self._send(HTTPStatus.NOT_FOUND, {"error": f"no such path {url.path!r}; use /date or /measure"})
            return
        texts = parse_qs(url.query, keep_blank_values=True).get("text")
        if texts is None:
            self._send(HTTPStatus.BAD_REQUEST, {"error": "give the date as ?text=..."})
            return
        if url.path == "/date":
            self._send(HTTPStatus.OK, reader(self.settings).read(texts[0]).as_flat())
        else:
            self._send(HTTPStatus.OK, measure_reader(self.settings).read(texts[0]).as_flat())


def make_server(port: int = PORT, settings: Settings = DEFAULT) -> ThreadingHTTPServer:
    """Return a server on 127.0.0.1 that reads dates with these settings (port 0: any free port)."""
    handler = type("Handler", (_Handler,), {"settings": settings})
    return ThreadingHTTPServer(("127.0.0.1", port), handler)
