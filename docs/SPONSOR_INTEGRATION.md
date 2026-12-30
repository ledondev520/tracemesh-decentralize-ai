# Sponsor integration boundary

The public event materials describe decentralized GPU orchestration, permanent storage, verifiable AI, open inference, and data sovereignty as eligible themes. They also describe sponsor rewards and judging factors. The prototype keeps those interfaces visible without turning a paid or account-gated call into a prerequisite.

## Nosana-compatible worker envelope

`trace_mesh.worker_contract.build_worker_request` produces a JSON job contract with a schema version, task digest, model digest, and required attestation fields. An authorized adapter can send this envelope to a Nosana worker and map the response to a private `Observation`.

## Arweave-compatible receipt manifest

`trace_mesh.arweave.build_manifest` emits deterministic JSON and v2 tags. The loopback testnet exercises POST and GET through the same client shape. No wallet, AR, gas, or mainnet write is used. Mainnet or public testnet use remains a separately authorized deployment step that requires its own credentials, fee policy, and readback receipt.

## Evidence boundary

This package does not call a sponsor API, use sponsor credits, create a wallet, buy tokens, or claim a sponsor award. The integration code demonstrates a portable interface and a real local round trip. It does not represent a live sponsor transaction.
