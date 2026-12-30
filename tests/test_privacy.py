import json
import unittest

from trace_mesh.canonical import digest_json
from trace_mesh.protocol import build_receipt, reveal_observation, verify_receipt


class PrivacyTests(unittest.TestCase):
    def test_receipt_has_only_digests_and_public_metadata(self):
        request_digest = digest_json({"case": "privacy"})
        model_digest = digest_json({"model": "private-test"})
        raw_prompt = "synthetic private medical record"
        raw_output = "synthetic diagnosis must stay private"
        observations = [
            reveal_observation(
                provider_id=f"p{index}", request_id="privacy-1", request_digest=request_digest,
                model_digest=model_digest, output=raw_output, score=0.8, nonce=f"n{index}",
                metadata={"secret": "redact-me"}
            ) for index in range(3)
        ]
        receipt = build_receipt(
            request_id="privacy-1", request_digest=request_digest, model_digest=model_digest,
            input_payload={"prompt": raw_prompt}, observations=observations, quorum=2
        )
        text = json.dumps(receipt.to_dict(), ensure_ascii=False)
        self.assertNotIn(raw_prompt, text)
        self.assertNotIn(raw_output, text)
        self.assertNotIn("redact-me", text)
        self.assertTrue(verify_receipt(receipt)["valid"])


if __name__ == "__main__":
    unittest.main()
