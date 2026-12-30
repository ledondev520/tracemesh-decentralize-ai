from __future__ import annotations

import copy
import json
import math
import unittest

from trace_mesh.canonical import canonical_json, digest_json
from trace_mesh.merkle import MerkleTree
from trace_mesh.protocol import (
    Observation,
    build_receipt,
    commit_observation,
    quorum_verify,
    reveal_observation,
    verify_commitment,
    verify_receipt,
)


class ProtocolTests(unittest.TestCase):
    request_id = "request-001"
    request_digest = digest_json({"prompt_digest": "fixture", "seed": 7})
    model_digest = digest_json({"model": "fixture", "revision": "v2"})

    def observations(self, *, corrupt: bool = False):
        return [
            reveal_observation(
                provider_id=f"p{index}",
                request_id=self.request_id,
                request_digest=self.request_digest,
                model_digest=self.model_digest,
                output="approved" if not (corrupt and index == 0) else "tampered",
                score=0.9 if not (corrupt and index == 0) else 0.2,
                nonce=f"nonce-{index}",
                epoch=3,
                metadata={"private": "must not enter receipt"},
            )
            for index in range(3)
        ]

    def test_commit_reveal_and_tamper_detection(self):
        commitment = commit_observation(
            "p0", "ok", "n0", request_digest=self.request_digest, model_digest=self.model_digest, epoch=3
        )
        self.assertTrue(
            verify_commitment(
                "p0", "ok", "n0", commitment, request_digest=self.request_digest, model_digest=self.model_digest, epoch=3
            )
        )
        self.assertFalse(
            verify_commitment(
                "p0", "changed", "n0", commitment, request_digest=self.request_digest, model_digest=self.model_digest, epoch=3
            )
        )

    def test_commitment_binds_request_model_epoch_and_nonce(self):
        base = commit_observation(
            "p0", "ok", "n0", request_digest="request-a", model_digest="model-a", epoch=1
        )
        self.assertNotEqual(
            base,
            commit_observation("p0", "ok", "n0", request_digest="request-b", model_digest="model-a", epoch=1),
        )
        self.assertNotEqual(
            base,
            commit_observation("p0", "ok", "n0", request_digest="request-a", model_digest="model-b", epoch=1),
        )
        self.assertNotEqual(
            base,
            commit_observation("p0", "ok", "n0", request_digest="request-a", model_digest="model-a", epoch=2),
        )
        self.assertNotEqual(
            base,
            commit_observation("p0", "ok", "n1", request_digest="request-a", model_digest="model-a", epoch=1),
        )

    def test_cross_request_replay_is_rejected(self):
        observations = self.observations()
        self.assertFalse(
            verify_commitment(
                observations[0].provider_id,
                observations[0].revealed_output or "",
                observations[0].nonce,
                observations[0].commitment,
                request_digest=digest_json({"different": True}),
                model_digest=self.model_digest,
                epoch=observations[0].epoch,
            )
        )
        decision = quorum_verify(
            observations,
            quorum=2,
            request_id=self.request_id,
            request_digest=digest_json({"different": True}),
            model_digest=self.model_digest,
        )
        self.assertFalse(decision["accepted"])
        self.assertEqual(decision["valid_observations"], 0)

    def test_non_finite_and_out_of_range_scores_are_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf"), -0.01, 1.01):
            with self.assertRaises(ValueError):
                reveal_observation(
                    provider_id="p0",
                    request_id=self.request_id,
                    request_digest=self.request_digest,
                    model_digest=self.model_digest,
                    output="ok",
                    score=value,
                    nonce="n",
                )
        with self.assertRaises(ValueError):
            canonical_json({"score": float("nan")})

    def test_quorum_accepts_two_honest_workers(self):
        decision = quorum_verify(
            self.observations(corrupt=True),
            quorum=2,
            request_id=self.request_id,
            request_digest=self.request_digest,
            model_digest=self.model_digest,
        )
        self.assertTrue(decision["accepted"])
        self.assertEqual(decision["agreeing_observations"], 2)
        self.assertEqual(decision["invalid_commitments"], 0)

    def test_quorum_rejects_single_worker(self):
        decision = quorum_verify(
            self.observations()[:1],
            quorum=2,
            request_id=self.request_id,
            request_digest=self.request_digest,
            model_digest=self.model_digest,
        )
        self.assertFalse(decision["accepted"])
        self.assertEqual(decision["reason"], "insufficient_agreement")

    def test_receipt_omits_raw_payload_and_metadata(self):
        raw_prompt = "synthetic private prompt"
        raw_output = "synthetic private output"
        receipt = build_receipt(
            request_id=self.request_id,
            request_digest=self.request_digest,
            model_digest=self.model_digest,
            input_payload={"prompt": raw_prompt},
            observations=self.observations(),
            quorum=2,
        )
        encoded = json.dumps(receipt.to_dict(), ensure_ascii=False)
        self.assertNotIn(raw_prompt, encoded)
        self.assertNotIn(raw_output, encoded)
        self.assertNotIn("private", encoded)
        self.assertNotIn("revealed_output", encoded)
        self.assertTrue(verify_receipt(receipt)["valid"])

    def test_offline_receipt_verifies_merkle_and_commit_reveal(self):
        receipt = build_receipt(
            request_id=self.request_id,
            request_digest=self.request_digest,
            model_digest=self.model_digest,
            input_payload={"x": 1},
            observations=self.observations(),
            quorum=2,
        )
        result = verify_receipt(receipt)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["checked_observations"], 3)
        self.assertEqual(result["observations_leaf_count"], 3)
        self.assertTrue(result["quorum_accepted"])

    def test_receipt_tampering_is_rejected(self):
        receipt = build_receipt(
            request_id=self.request_id,
            request_digest=self.request_digest,
            model_digest=self.model_digest,
            input_payload={"x": 1},
            observations=self.observations(),
            quorum=2,
        ).to_dict()
        tampered = copy.deepcopy(receipt)
        tampered["observations"][0]["request_digest"] = digest_json({"tampered": True})
        self.assertFalse(verify_receipt(tampered)["valid"])
        tampered = copy.deepcopy(receipt)
        tampered["merkle_proofs"][0]["proof"][0]["sibling"] = "0" * 64
        self.assertFalse(verify_receipt(tampered)["valid"])
        tampered = copy.deepcopy(receipt)
        tampered["observations_leaf_count"] = 4
        self.assertFalse(verify_receipt(tampered)["valid"])

    def test_receipt_rejects_plaintext_injection(self):
        receipt = build_receipt(
            request_id=self.request_id,
            request_digest=self.request_digest,
            model_digest=self.model_digest,
            input_payload={"x": 1},
            observations=self.observations(),
            quorum=2,
        ).to_dict()
        receipt["observations"][0]["revealed_output"] = "secret"
        self.assertFalse(verify_receipt(receipt)["valid"])

    def test_build_receipt_rejects_invalid_commitment_observation(self):
        observations = self.observations()
        observations[0] = Observation(
            provider_id=observations[0].provider_id,
            request_id=observations[0].request_id,
            request_digest=observations[0].request_digest,
            model_digest=observations[0].model_digest,
            output_digest=observations[0].output_digest,
            score=observations[0].score,
            commitment="0" * 64,
            epoch=observations[0].epoch,
            nonce=observations[0].nonce,
            revealed_output=observations[0].revealed_output,
        )
        with self.assertRaises(ValueError):
            build_receipt(
                request_id=self.request_id,
                request_digest=self.request_digest,
                model_digest=self.model_digest,
                input_payload={"x": 1},
                observations=observations,
                quorum=2,
            )

    def test_merkle_proof(self):
        leaves = [digest_json({"leaf": index}) for index in range(3)]
        tree = MerkleTree(leaves)
        self.assertTrue(tree.root)
        self.assertTrue(MerkleTree.verify(tree.proof(2)))
        proof = tree.proof(2)
        bad = type(proof)(proof.index, proof.siblings, digest_json("changed"), proof.root)
        self.assertFalse(MerkleTree.verify(bad))

    def test_malformed_observation_is_rejected_without_crashing(self):
        malformed = Observation(
            provider_id="p0", request_id=self.request_id, request_digest=self.request_digest,
            model_digest=self.model_digest, output_digest="bad", score=math.nan,
            commitment="bad", epoch=0, nonce="n", revealed_output="ok"
        )
        decision = quorum_verify([malformed], quorum=1)
        self.assertFalse(decision["accepted"])
        self.assertEqual(decision["valid_observations"], 0)


if __name__ == "__main__":
    unittest.main()
