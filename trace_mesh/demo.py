"""Offline demo and local testnet round-trip."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .arweave import ArweaveGatewayClient, build_manifest
from .canonical import digest_json
from .local_testnet import LocalArweaveTestnet
from .protocol import build_receipt, reveal_observation, verify_receipt


def make_demo_receipt():
    request_id = "demo-001"
    task = {"task": "classify", "features": [1, 2, 3]}
    request_digest = digest_json(task)
    model_digest = digest_json({"model": "demo", "revision": "v2"})
    observations = [
        reveal_observation(
            provider_id=f"worker-{index}",
            request_id=request_id,
            request_digest=request_digest,
            model_digest=model_digest,
            output="accepted",
            score=0.91,
            nonce=f"nonce-{index}",
            epoch=7,
        )
        for index in range(3)
    ]
    return build_receipt(
        request_id=request_id,
        request_digest=request_digest,
        model_digest=model_digest,
        input_payload=task,
        observations=observations,
        quorum=2,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="TraceMesh offline receipt demo")
    parser.add_argument("--testnet", action="store_true", help="round-trip through the local Arweave-shaped testnet")
    parser.add_argument("--write", type=Path, help="write the redacted example receipt JSON")
    args = parser.parse_args()
    receipt = make_demo_receipt()
    if args.write:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(json.dumps(receipt.to_dict(), ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    manifest = build_manifest(receipt.to_dict(), batch_root=receipt.observations_root)
    result = {
        "receipt": receipt.to_dict(),
        "verification": verify_receipt(receipt),
        "manifest_id": manifest.local_id,
        "manifest_bytes": len(manifest.bytes()),
    }
    if args.testnet:
        with LocalArweaveTestnet() as testnet:
            client = ArweaveGatewayClient(testnet.base_url)
            tx_id = client.post_manifest(manifest)
            result["testnet"] = {"tx_id": tx_id, "round_trip": client.get_manifest(tx_id)}
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
