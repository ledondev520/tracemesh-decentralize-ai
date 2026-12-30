"""Arweave-shaped manifest builder and zero-cost HTTP client.

The client never creates a wallet, signs a transaction, or contacts mainnet in
this package. The local testnet exercises the deterministic HTTP shape only.
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping

from .canonical import canonical_bytes, sha256_hex


@dataclass(frozen=True)
class Manifest:
    data: Mapping[str, Any]
    tags: tuple[tuple[str, str], ...]
    content_type: str = "application/json"

    def to_dict(self) -> dict[str, Any]:
        return {
            "data": self.data,
            "tags": [{"name": key, "value": value} for key, value in self.tags],
            "content_type": self.content_type,
            "sha256": sha256_hex(canonical_bytes(self.data)),
        }

    def bytes(self) -> bytes:
        return canonical_bytes(self.to_dict())

    @property
    def local_id(self) -> str:
        return sha256_hex(self.bytes())


def build_manifest(receipt: Mapping[str, Any], *, batch_root: str) -> Manifest:
    return Manifest(
        data={"receipt": dict(receipt), "batch_root": batch_root},
        tags=(
            ("App-Name", "TraceMesh"),
            ("Content-Type", "application/json"),
            ("Receipt-Schema", "tracemesh.receipt.v2"),
        ),
    )


class ArweaveGatewayClient:
    def __init__(self, base_url: str, timeout: float = 5.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def post_manifest(self, manifest: Manifest) -> str:
        body = manifest.bytes()
        request = urllib.request.Request(
            self.base_url + "/tx",
            data=body,
            headers={"Content-Type": manifest.content_type, "X-TraceMesh-SHA256": sha256_hex(body)},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return str(payload["id"])

    def get_manifest(self, tx_id: str) -> dict[str, Any]:
        request = urllib.request.Request(self.base_url + "/tx/" + tx_id + "/data", method="GET")
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))
