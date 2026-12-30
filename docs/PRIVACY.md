# Privacy and redaction

The receipt schema contains request ID, request digest, model digest, input digest, winning output digest, score, provider IDs, commitments, epoch and nonce values, observation content digests, a Merkle root, inclusion proofs, and the leaf count. It excludes raw prompts, raw model outputs, email addresses, credentials, wallet addresses, and worker logs.

A worker reveal object can carry a raw output in process memory so the private verifier can recompute its output digest. `build_receipt` removes that field before serialization. `verify_receipt` rejects any receipt observation that tries to add `output`, `revealed_output`, or `metadata`.

Hashing is not a complete privacy solution. Low-entropy inputs can be guessed and hashed offline. A production deployment should keep raw inputs and outputs in an encrypted private store, enforce access control, and define retention and deletion rules. The public receipt is evidence of a private event, not a replacement for data governance.

`tests/test_privacy.py` uses synthetic private strings and checks that neither the strings nor private metadata appear in the receipt. `scripts/privacy_scan.py` scans text artifacts for email addresses, private-key markers, common cloud-token prefixes, and machine-private paths.
