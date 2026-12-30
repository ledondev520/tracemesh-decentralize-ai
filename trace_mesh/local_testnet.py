"""Ephemeral Arweave-shaped testnet used for repeatable integration tests."""

from __future__ import annotations

import json
import re
import threading
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .canonical import sha256_hex


_MAX_BODY_BYTES = 1_048_576
_TX_ID = re.compile(r"^[0-9a-f]{64}$")


class _Handler(BaseHTTPRequestHandler):
    def __init__(self, *args: Any, store: dict[str, bytes], **kwargs: Any) -> None:
        self.store = store
        super().__init__(*args, **kwargs)

    def log_message(self, _format: str, *_args: Any) -> None:
        return

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/tx":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            self.send_error(400, "invalid Content-Length")
            return
        if size < 0 or size > _MAX_BODY_BYTES:
            self.send_error(413, "payload too large")
            return
        body = self.rfile.read(size)
        if len(body) != size:
            self.send_error(400, "truncated body")
            return
        tx_id = sha256_hex(body)
        self.store[tx_id] = body
        payload = json.dumps({"id": tx_id}, sort_keys=True).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802
        prefix = "/tx/"
        suffix = "/data"
        if not (self.path.startswith(prefix) and self.path.endswith(suffix)):
            self.send_error(404)
            return
        tx_id = self.path[len(prefix) : -len(suffix)]
        if not _TX_ID.fullmatch(tx_id):
            self.send_error(400, "invalid transaction id")
            return
        body = self.store.get(tx_id)
        if body is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class LocalArweaveTestnet:
    """Context manager for an isolated loopback HTTP testnet with no spend."""

    def __init__(self) -> None:
        self.store: dict[str, bytes] = {}
        handler = partial(_Handler, store=self.store)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        host, port = self.server.server_address
        return f"http://{host}:{port}"

    def __enter__(self) -> "LocalArweaveTestnet":
        self.thread.start()
        return self

    def __exit__(self, *_exc: Any) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
