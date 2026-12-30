# TraceMesh v2 validation record

**Validation date** 2026-12-30

## Scope

This batch contains the Decentralize AI prototype, evidence, article draft, tests, offline verifier, static browser demo, and release records. It does not modify shared repository code, the radar database, a sponsor account, or an external submission. The earlier v1 and prep directories remain separate.

## Automated checks

| Check | Result |
| --- | --- |
| `python3 -m unittest discover -s tests -q -b` | PASS, 18 tests |
| `python3 -m compileall -q trace_mesh tests benchmarks scripts` | PASS |
| `python3 benchmarks/run_benchmark.py --requests 1000` | PASS, 3,000 scenario requests plus 100 end-to-end receipt checks |
| `python3 -m trace_mesh --testnet` | PASS, loopback POST and GET round trip |
| `python3 scripts/verify_receipt.py examples/receipt.json` | PASS, 3 observations, 2-of-3 quorum, all proofs valid |
| `python3 scripts/privacy_scan.py .` | PASS, no email, key, cloud-token, or machine-private path hits |
| `python3 scripts/check_links.py .` | PASS, 12 unique links reachable; two authoritative pages returned automated-request 403 and were recorded as reachable but protected |
| `node scripts/validate_static_demo.js` | PASS, WebCrypto commitment and Merkle verification plus tamper-negative check |
| English purity and release hygiene scan | PASS, zero CJK codepoints and zero template marker strings |
| `sha256sum -c SHA256SUMS.txt` | PASS after final manifest generation |

## Protocol security evidence

The commitment schema is `tracemesh.commitment.v2`. It binds `provider_id`, `request_digest`, `model_digest`, `epoch`, `nonce`, and `output_digest`. Unit tests change each binding field and confirm that the commitment no longer verifies. A cross-request replay test passes an observation to a different request digest and confirms zero valid observations.

Canonical JSON uses `allow_nan=False`. Score validation rejects NaN, Infinity, negative values, values above 1, and booleans. The receipt verifier repeats these checks on untrusted JSON and fails closed without embedding raw output.

The independent verifier checks request and model binding, every digest-level commitment, exact output quorum, score tolerance, every Merkle sibling path, the explicit leaf count, and the receipt self-digest. Positive and negative CLI tests cover a valid receipt, a changed sibling, and a non-finite score.

## Benchmark evidence

The benchmark runs 1,000 requests in each scenario. The measured rows are stored in `results/benchmark_results.json` and `results/benchmark_results.csv`.

| Scenario | Accepted | Availability | False accepts | Median | P95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Three honest workers | 1,000 / 1,000 | 100% | 0 | 0.0243 ms | 0.0251 ms |
| One Byzantine worker | 1,000 / 1,000 | 100% | 0 | 0.0247 ms | 0.0252 ms |
| Two colluding Byzantine workers | 1,000 / 1,000 | 100% | 1,000 | 0.0242 ms | 0.0252 ms |

The end-to-end `build_receipt + verify_receipt + all Merkle proofs` sample measured 100 valid iterations with a 0.0766 ms median and a 0.0796 ms P95 in the final run. Timings are local Python measurements and exclude model inference, network transfer, GPU scheduling, and storage settlement. The colluding row is an intentional negative result.

## Static Live Demo evidence

`play_static_demo/index.html` is a single-file, zero-backend page. It embeds the measured experiment data, computes request-bound commitments with browser WebCrypto SHA-256, verifies the redacted example receipt and all Merkle proofs, and rejects a tampered sibling. It has zero external scripts, stylesheets, fonts, images, or network calls. The directory is prepared for a later authorized deployment to `/play/tracemesh-decentralize-ai/`. This batch does not claim a public deployment or external live receipt.

## Privacy, compliance, and submission boundary

The receipt stores digests and public metadata only. The compliance decision card is separate from the English article. It records that the public event pages do not establish a complete AR payout policy for Mainland China and that MX rewards are limited to eligible and regulated jurisdictions.

No wallet, token purchase, KYC, sponsor API, paid traffic, external message, publication, prize claim, or new cash spend occurred. The package is technically ready for review. An owner decision remains required before prize-specific submission language or an external demo URL is asserted.

## File integrity

`SHA256SUMS.txt` is a self-excluding file list covering the release package. After any change to a listed file, regenerate it with `python3 scripts/make_manifest.py .` and rerun all checks above.
