"""Sponsor-neutral worker contract for decentralized jobs."""

from __future__ import annotations

from typing import Any, Mapping

from .canonical import digest_json, sha256_hex


def build_worker_request(task: Mapping[str, Any], *, model_bytes: bytes) -> dict[str, Any]:
    """Create a portable job envelope with request and model content addresses."""
    task_value = dict(task)
    return {
        "schema": "tracemesh.worker-request.v2",
        "task": task_value,
        "model_digest": sha256_hex(model_bytes),
        "request_digest": digest_json(task_value),
        "required_outputs": [
            "request_digest",
            "model_digest",
            "output_digest",
            "score",
            "provider_id",
            "epoch",
            "nonce",
            "commitment",
        ],
    }
