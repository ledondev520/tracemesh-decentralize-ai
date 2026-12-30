import unittest

from trace_mesh.arweave import ArweaveGatewayClient, build_manifest
from trace_mesh.demo import make_demo_receipt
from trace_mesh.local_testnet import LocalArweaveTestnet


class LocalTestnetTests(unittest.TestCase):
    def test_post_get_round_trip_and_isolated_store(self):
        receipt = make_demo_receipt()
        manifest = build_manifest(receipt.to_dict(), batch_root=receipt.observations_root)
        with LocalArweaveTestnet() as first:
            client = ArweaveGatewayClient(first.base_url)
            tx_id = client.post_manifest(manifest)
            self.assertEqual(tx_id, manifest.local_id)
            fetched = client.get_manifest(tx_id)
            self.assertEqual(fetched["data"]["receipt"]["request_id"], "demo-001")
        with LocalArweaveTestnet() as second:
            client = ArweaveGatewayClient(second.base_url)
            with self.assertRaises(Exception):
                client.get_manifest(tx_id)


if __name__ == "__main__":
    unittest.main()
