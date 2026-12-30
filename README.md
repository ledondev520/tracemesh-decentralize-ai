# TraceMesh v2

TraceMesh is a dependency-free reference implementation for verifiable decentralized AI inference. It binds a request digest, model digest, provider commitment, output digest, epoch, nonce, evaluation score, and Merkle root into a redacted receipt. The receipt contains no prompt, raw model output, or private worker metadata.

The package is the v2 rework of the Decentralize AI prototype. It keeps the protocol small enough to audit while making replay, malformed numbers, proof tampering, and redaction failures explicit test cases.

## Implemented controls

- canonical JSON with `allow_nan=False`
- score normalization that rejects booleans, NaN, Infinity, values below 0, and values above 1
- commit-reveal binding to `request_digest`, `model_digest`, `epoch`, `nonce`, and `output_digest`
- constant-time commitment comparison with `hmac.compare_digest`
- request, model, provider, and epoch binding during quorum verification
- redacted receipts with digest-level reveal evidence and no raw output field
- Merkle inclusion proofs with an explicit observation leaf count
- independent standard-library offline verifier at `scripts/verify_receipt.py`
- local Arweave-shaped POST/GET testnet with instance-local storage and a body-size limit
- sponsor-neutral worker envelope with content-addressed request and model fields
- deterministic 1,000-request benchmark and end-to-end receipt verification timing
- zero-backend browser demo using WebCrypto SHA-256 for commitment and Merkle checks
- deterministic SVG and PNG architecture and benchmark assets

## Quick start

From this directory with Python 3.10 or newer

```sh
python3 -m unittest discover -s tests -q
python3 benchmarks/run_benchmark.py --requests 1000
python3 -m trace_mesh --testnet
python3 scripts/verify_receipt.py examples/receipt.json
python3 scripts/privacy_scan.py .
sha256sum -c SHA256SUMS.txt
```

The verifier prints a JSON result and exits with status 0 only when every commitment, request/model binding, 2-of-3 quorum condition, Merkle proof, leaf count, and self-digest is valid. It reads one JSON file and performs no network action.

## Protocol sketch

1. The coordinator creates a canonical request digest and model digest.
2. Each worker computes an output privately and commits to its output digest with provider ID, request digest, model digest, epoch, and nonce.
3. After the commit phase, workers reveal their outputs to the coordinator. The private verifier checks the commitment and output digest.
4. Exact output digest groups are formed. The largest group must reach quorum and its scores must be finite, within `[0, 1]`, and within tolerance.
5. The receipt stores only the redacted observation fields, their content digests, a Merkle root, all inclusion proofs, the leaf count, and the aggregate decision.
6. A standalone verifier can check the receipt offline. Raw outputs can remain in a private store and are not needed for the digest-level public proof.

A two-of-three quorum tolerates one unavailable or Byzantine worker. Two colluding workers can still force a shared wrong output. The benchmark preserves that negative result.

## Browser demo

`play_static_demo/index.html` is a self-contained static page. It embeds the measured benchmark data, recalculates a redacted commitment with browser WebCrypto, verifies all example Merkle proofs, and runs a sibling-tamper negative check. It has no script, stylesheet, font, image, or data dependency outside the file.

The static directory is ready for a later authorized deployment at the requested `/play/tracemesh-decentralize-ai/` route. This batch does not claim that a public deployment or external receipt has already occurred.

## Evidence boundary

The benchmark measures this local Python proof path. It excludes model inference, GPU scheduling, network transfer, provider independence, Arweave settlement, and publication. The local testnet proves the HTTP serialization path only. No wallet, token purchase, KYC flow, sponsor API call, mainnet write, submission, or paid traffic is used.

## License

MIT. Independent prototype. No vendor affiliation.


## Live Static Demo

- Zero-backend WebCrypto verifier & benchmark explorer: https://withkeya.com/play/tracemesh-decentralize-ai/
