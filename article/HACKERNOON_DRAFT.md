---
title: "A Quorum Is Not a Trust Model: Making Decentralized AI Inference Auditable"
subtitle: "TraceMesh binds request context, provider commitments, redacted receipts, and offline proofs without storing a user's prompt"
tags:
  - decentralized-ai-hackathon
  - decentralized-ai
  - ai-inference
  - arweave
  - ai-infrastructure
  - open-source
ai_allowed_disclose: true
---

# A Quorum Is Not a Trust Model: Making Decentralized AI Inference Auditable

Decentralized AI is often framed as a routing problem. Send a request to several workers, accept an answer, and call the system resilient because no single GPU owns the whole pipeline. That framing skips the evidence problem. A requester still needs to know which request and model were evaluated, whether a worker changed its result between phases, whether a receipt was edited later, and whether two workers are independent or simply copying one another.

TraceMesh is a small protocol for that evidence layer. It turns one inference event into a content-addressed, redacted receipt. Three workers commit before reveal. Each commitment binds the provider ID, request digest, model digest, epoch, nonce, and output digest. The verifier checks the private reveals, groups exact output digests, and accepts a configurable quorum. The receipt stores only hashes, scores, provider IDs, commitments, and a Merkle root with inclusion proofs. It does not store the prompt, the raw output, or private worker metadata.

The implementation is intentionally modest. It does not claim that two-of-three agreement defeats a cartel. The benchmark includes two colluding workers and records the resulting false accepts. That negative result identifies the point where provider identity, model attestation, stake, or an independent evaluation set must enter the design.

![TraceMesh v2 evidence path](assets/architecture.png)

## The real problem is evidence, not a confidence badge

A conventional inference API usually returns one answer and one latency number. That is enough for a demo. It is weak evidence for a distributed system. A worker can load a different model after a deployment, normalize an input differently, or return a cached answer without exposing the change. A coordinator can also rewrite a mutable log after the fact.

A useful receipt should answer five questions.

- Which request was evaluated?
- Which model artifact was addressed?
- What did each provider commit to before seeing another provider's reveal?
- How many providers agreed, and did their scores stay within tolerance?
- Can another verifier recompute the same evidence without trusting the coordinator's database?

TraceMesh answers those questions with deterministic bytes. The request digest is a SHA-256 digest of canonical JSON. The model digest is the SHA-256 digest of the model artifact. The commitment is a canonical JSON object with the following fields.

```json
{"epoch":7,"model_digest":"model digest","nonce":"nonce-0","output_digest":"output digest","provider_id":"worker-0","request_digest":"request digest","schema":"tracemesh.commitment.v2"}
```

Changing any one of these fields changes the commitment. This is the security correction made in v2. The nonce still distinguishes a reveal instance, while the request and model digests stop the same commitment from being replayed across different request or model contexts. The verifier compares the recomputed commitment with `hmac.compare_digest` and rejects a mismatched reveal before quorum calculation.

This is a narrow integrity claim. A commitment proves that a provider opened the digest it committed to. It does not prove that the provider ran the declared weights, that the provider is independent, or that the output is useful.

## The protocol in one page

A coordinator creates a request envelope with a task digest and model digest. The same envelope is sent to three providers. Each provider computes privately and returns a commitment. After the commit phase, the coordinator requests reveals.

The private verifier performs these checks for every observation.

1. The provider ID is unique in the request.
2. The request ID, request digest, model digest, epoch, and nonce are well-formed and in the expected context.
3. The commitment matches the revealed output digest and all bound fields.
4. The output digest matches the private revealed output.
5. The score is a finite number in the closed interval from 0 to 1.
6. The largest exact-output group reaches the configured quorum and the agreeing scores stay within tolerance.

A valid decision produces a receipt with the winning output digest and the median score of the agreeing providers. The public observation records keep the commitment and digest-level reveal evidence, but deliberately remove `revealed_output` and metadata. This keeps the public proof useful without turning it into a second copy of the private inference payload.

Each redacted observation is hashed into an ordered leaf. The batch stores the observation digests, a binary Merkle root, one sibling path per observation, and an explicit leaf count. A separate verifier recomputes the redacted observation digests, checks every commitment, verifies every sibling path, and checks the two-of-three decision. The leaf count matters because duplicated-last-node padding otherwise makes odd-sized trees easy to misread.

## Why commit before reveal

If workers reveal at the same time, a late worker can copy the first answer. That creates visible agreement without independent computation. Commit-reveal makes the order explicit. A worker first publishes a digest commitment. The reveal comes later and must match it.

Commit-reveal gives the coordinator a precise failure class. A provider that changes its answer between phases has an invalid commitment. A provider that reveals the same digest as another provider may be independent or may be copying. The protocol can prove the first fact. It cannot infer the second fact from hashes alone.

The distinction resembles the broader lesson in Lamport, Shostak, and Pease's [*The Byzantine Generals Problem*](https://doi.org/10.1145/357172.357176). A quorum rule is a mechanism for agreement under an assumed fault model. It is not a complete identity or incentive model. TraceMesh exposes the assumption instead of compressing it into a single confidence score.

Merkle trees provide a compact way to audit ordered content. The construction follows the authenticated-data-structure idea associated with Merkle's [1988 paper](https://doi.org/10.1007/3-540-48184-2_32). The v2 tree uses explicit leaf and node domain prefixes, then records the leaf count beside the root. The result is a small proof format that can be checked by Python or by the browser demo without a service account.

## Keeping private inputs out of a public receipt

The receipt contains `input_digest`, `request_digest`, and `output_digest`. It does not contain the prompt, output text, a user's email address, a wallet address, or a worker log. The privacy test uses synthetic private strings and confirms that none of them appears in the serialized receipt. The verifier also rejects an observation that tries to add an `output`, `revealed_output`, or `metadata` field after the fact.

Hashing is not a complete privacy solution. Low-entropy inputs can be guessed and hashed offline. A production deployment should use an encrypted private store for raw inputs and outputs, access-controlled logs, a retention policy, and a deletion policy. The public receipt is evidence of a private event, not a replacement for data governance.

## A permanent-ready manifest without a paid upload

Arweave's [developer documentation](https://docs.arweave.net/build) describes permanent, content-addressed data and gateway access. TraceMesh emits a deterministic JSON manifest with `App-Name=TraceMesh`, `Content-Type=application/json`, and `Receipt-Schema=tracemesh.receipt.v2` tags. The manifest includes the redacted receipt and its observation root.

The reference run uses an ephemeral loopback HTTP testnet with Arweave-shaped `POST /tx` and `GET /tx/{id}/data` routes. The client posts a manifest, receives a content-derived transaction ID, reads the manifest back, and shuts down. This proves the serialization and HTTP integration path without creating a wallet, buying AR, paying gas, or writing to Arweave mainnet.

That cost boundary matters for an open hackathon prototype. Sponsor integration should be visible in the architecture, but a zero-cash build should not quietly become a paid transaction. Replacing the loopback gateway with an authorized endpoint is a separate deployment step with its own credential, fee, and readback policy.

## A worker contract that travels with a GPU job

TraceMesh includes a provider-neutral worker envelope with a schema version, task digest, model digest, and required attestation fields. The envelope can be mapped to a [Nosana worker](https://learn.nosana.com/) without changing the receipt verifier. The marketplace schedules a job. The protocol specifies the evidence that the job must return. The storage adapter anchors the evidence.

This separation is useful because scheduler, verifier, and storage can evolve independently. The current package does not call a sponsor API or claim a sponsor credit. A local proof-checking benchmark is not a measurement of GPU scheduling latency, model quality, or permanent-storage settlement.

## What the benchmark measured

The benchmark ran 1,000 requests in each scenario on Python 3.12. Each request created three observations and measured observation construction, SHA-256 commitments, reveal verification, exact-digest grouping, quorum calculation, and score aggregation. The end-to-end sample additionally built a redacted receipt and verified every Merkle proof.

| Scenario | Accepted | Availability | False accepts | Median protocol time | P95 protocol time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Three honest workers | 1,000 / 1,000 | 100% | 0 | 0.0243 ms | 0.0251 ms |
| One Byzantine worker | 1,000 / 1,000 | 100% | 0 | 0.0247 ms | 0.0252 ms |
| Two colluding Byzantine workers | 1,000 / 1,000 | 100% | 1,000 | 0.0242 ms | 0.0252 ms |

The observed local verifier throughput was about 40,400 to 41,000 requests per second. The end-to-end `build_receipt + verify_receipt` sample measured a 0.0766 ms median and 0.0796 ms P95 across 100 iterations. These numbers measure a small Python proof path on short strings. They should not be compared with an inference service. Network transfer, model execution, provider scheduling, retries, and storage settlement will dominate in a real deployment.

![TraceMesh benchmark comparison](assets/benchmark_comparison.png)

The first two rows show the intended property. One bad worker does not prevent an honest two-worker quorum. The third row shows the boundary. Two workers can agree on the same forged output and satisfy a two-of-three quorum. The verifier has no independent fact that lets it distinguish the colluding pair from the honest pair.

## Relation to the Round 1 field

The official [Round 1 winners page](https://decentralizeai.tech/winners) lists projects including [SealedBench](https://decentralizeai.tech/winners), [ModelSeal](https://decentralizeai.tech/winners), and [Proof of Assay](https://decentralizeai.tech/winners). Those projects make different parts of the evidence problem visible. SealedBench focuses on freezing benchmark questions before they are known. ModelSeal focuses on model-file integrity and storage. Proof of Assay combines deterministic audit rules with inference and receipts.

TraceMesh complements that field with a narrower claim. It addresses request-bound commit-reveal and portable receipt verification across workers, while deliberately leaving model attestation, benchmark secrecy, and provider incentives as separate layers. The comparison is about scope. It does not claim that TraceMesh replaces those systems or reproduces their measurements.

The [HackerNoon Round 1 announcement](https://hackernoon.com/decentralize-ai-hackathon-first-round-winners-announced) says finalist review considered idea strength, sponsor-credit use, sponsor-technology implementation, and the story documenting the build. TraceMesh documents the implementation boundary clearly. It includes a real loopback POST/GET round trip and a zero-backend browser verifier while making no claim of a paid sponsor transaction.

## Failure modes that remain visible

TraceMesh rejects a changed output after commitment. It rejects duplicate provider IDs. It rejects a one-worker result when the quorum is two. It rejects non-finite and out-of-range scores. It rejects a receipt with a changed request or model digest, a changed Merkle sibling, a wrong leaf count, or an injected plaintext field.

It does not solve model poisoning. It does not prove that the model digest describes the weights actually loaded by a GPU. It does not prove geographic independence or legal compliance of a provider. It does not make a token reward available in a restricted jurisdiction. These questions belong in deployment policy and sponsor terms. The event's [FAQ](https://decentralizeai.tech/faq), [judging rubric](https://decentralizeai.tech/judges), and [prizes page](https://decentralizeai.tech/prizes) are the sources for current public contest descriptions. The package's separate compliance card records the remaining jurisdiction questions without mixing them into the article's technical claims.

A practical production extension would add a provider registry with independent identities, model attestation from a trusted execution environment, a stake or reputation layer, and a reference evaluation set. Each addition introduces a new trust assumption. The receipt should name those assumptions instead of hiding them behind an opaque score.

## Why this is useful for decentralized AI

Decentralized infrastructure earns trust when a user can leave one provider and still verify the result elsewhere. TraceMesh keeps the verifier small and the receipt portable. The same receipt can be checked by a local script, a worker-side monitor, or a static browser page. The storage backend can change without changing the proof format.

That portability matters more than a colorful dashboard. A dashboard can make one deployment easy to browse. A receipt can let a different deployment audit the event. The former improves presentation. The latter improves exit.

The project makes a deliberately bounded claim. A quorum is a mechanism for agreement. It is not a trust model. The difference becomes visible when two workers collude, when a model digest is wrong, or when a receipt is public but its underlying prompt should remain private. Building those cases into the prototype is a stronger contribution than promising that decentralization removes every form of trust.

## Reproducibility and demo

The complete reference package is dependency-free at runtime and includes source, tests, benchmark code, benchmark JSON and CSV, a local testnet, a standalone offline verifier, architecture assets, the static browser demo, and a self-excluding SHA-256 manifest. Run these commands from the package root.

```sh
python3 -m unittest discover -s tests -q
python3 benchmarks/run_benchmark.py --requests 1000
python3 -m trace_mesh --testnet
python3 scripts/verify_receipt.py examples/receipt.json
python3 scripts/privacy_scan.py .
sha256sum -c SHA256SUMS.txt
```

`play_static_demo/index.html` is a zero-backend page. It embeds the measured experiment data, computes the commitment with browser WebCrypto, verifies the redacted example receipt and Merkle proofs, and rejects a tampered sibling. It has no external resource dependency. The package is prepared for a later authorized deployment to the requested `/play/tracemesh-decentralize-ai/` route. This batch does not claim that a public URL or external publication receipt already exists.

The package is MIT-licensed and independent. It contains no API key, wallet, private data, or external submission receipt.

## AI disclosure

`ai_allowed_disclose: true`

AI tools assisted with outline drafting, copy editing, and inspection of public event pages. The protocol design, implementation, test cases, benchmark code, measured results, security boundaries, privacy checks, and linked sources were reviewed and run locally by the author. This disclosure describes the actual assistance used. No AI tool was used to create an external submission receipt or to represent an unperformed sponsor transaction as completed.
