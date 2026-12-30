import unittest

from trace_mesh.worker_contract import build_worker_request


class WorkerContractTests(unittest.TestCase):
    def test_contract_is_content_addressed(self):
        request = build_worker_request({"prompt_digest": "abc", "seed": 7}, model_bytes=b"weights")
        self.assertEqual(request["schema"], "tracemesh.worker-request.v2")
        self.assertEqual(len(request["model_digest"]), 64)
        self.assertEqual(len(request["request_digest"]), 64)
        self.assertIn("commitment", request["required_outputs"])
        self.assertIn("epoch", request["required_outputs"])


if __name__ == "__main__":
    unittest.main()
