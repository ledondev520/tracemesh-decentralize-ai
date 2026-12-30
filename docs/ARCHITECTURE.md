# TraceMesh v2 architecture

TraceMesh sends one content-addressed request to three workers, collects commitments before reveals, verifies each private reveal, and accepts only an exact output-digest quorum. The public receipt contains digest evidence and public scores. Prompts, raw outputs, and worker metadata stay outside the receipt.

```mermaid
flowchart LR
    A[Task + model bytes] --> B[Canonical request and model digests]
    B --> C1[Worker 1]
    B --> C2[Worker 2]
    B --> C3[Worker 3]
    C1 --> D[Commit: provider + request + model + epoch + nonce + output digest]
    C2 --> D
    C3 --> D
    D --> E[Private reveal and constant-time verification]
    E --> F[Exact output-digest grouping]
    F --> G{2-of-3 quorum and score range?}
    G -- no --> H[Reject and retain private diagnostic]
    G -- yes --> I[Redacted receipt with median score]
    I --> J[Merkle root, proofs, and leaf count]
    J --> K[Arweave-shaped manifest]
    K --> L[Loopback testnet or separately authorized gateway]
```

The release image is [`article/assets/architecture.png`](../article/assets/architecture.png), with the source SVG at [`article/assets/architecture.svg`](../article/assets/architecture.svg).

## Commitment binding

The canonical commitment object is:

```json
{"epoch":7,"model_digest":"…","nonce":"nonce-0","output_digest":"…","provider_id":"worker-0","request_digest":"…","schema":"tracemesh.commitment.v2"}
```

`commit_observation` hashes this object. `verify_commitment` recomputes it from the private output and uses `hmac.compare_digest`. The redacted verifier recomputes the same commitment from the stored output digest. Changing the request digest, model digest, epoch, nonce, provider, or output digest changes the commitment and fails verification.

## Receipt structure

A v2 receipt contains the request and model identifiers, input and winning output digests, score, quorum, redacted observation records, observation digests, a Merkle root, inclusion proofs, and `observations_leaf_count`. The leaf count is checked against the observation list so odd-level duplicate padding cannot silently change the batch cardinality.

## Trust model

- Integrity comes from canonical serialization, SHA-256, request/model-bound commit-reveal, self-digests, and Merkle proofs.
- Availability comes from three workers. One worker can be unavailable or Byzantine while two honest workers still agree.
- Agreement is bounded by the quorum assumption. Two colluding workers can pass a two-of-three quorum with the same wrong output.
- A production deployment still needs provider identity, model attestation, an independent evaluation set, and an explicit retention policy.

## Arweave mapping

The manifest emits `App-Name=TraceMesh`, `Content-Type=application/json`, and `Receipt-Schema=tracemesh.receipt.v2`. `ArweaveGatewayClient` uses the same HTTP shape for the loopback testnet and a supplied gateway. It deliberately does not implement wallet signing or automatic uploads.
