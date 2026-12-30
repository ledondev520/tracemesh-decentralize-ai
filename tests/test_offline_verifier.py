from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from trace_mesh.demo import make_demo_receipt

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "verify_receipt.py"


class OfflineVerifierTests(unittest.TestCase):
    def test_cli_positive_and_negative_tamper(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt_path = root / "receipt.json"
            receipt = make_demo_receipt().to_dict()
            receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
            positive = subprocess.run(
                [sys.executable, str(CLI), str(receipt_path)], cwd=ROOT, capture_output=True, text=True
            )
            self.assertEqual(positive.returncode, 0, positive.stderr)
            self.assertTrue(json.loads(positive.stdout)["valid"])
            tampered = copy.deepcopy(receipt)
            tampered["merkle_proofs"][1]["proof"][0]["side"] = "invalid"
            receipt_path.write_text(json.dumps(tampered), encoding="utf-8")
            negative = subprocess.run(
                [sys.executable, str(CLI), str(receipt_path)], cwd=ROOT, capture_output=True, text=True
            )
            self.assertEqual(negative.returncode, 1)
            self.assertFalse(json.loads(negative.stdout)["valid"])

    def test_cli_rejects_non_finite_score(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "receipt.json"
            value = make_demo_receipt().to_dict()
            value["observations"][0]["score"] = float("nan")
            path.write_text(json.dumps(value), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(CLI), str(path)], cwd=ROOT, capture_output=True, text=True
            )
            self.assertEqual(result.returncode, 1)
            self.assertFalse(json.loads(result.stdout)["valid"])


if __name__ == "__main__":
    unittest.main()
