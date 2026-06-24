import unittest
from ingestion_engine import TransactionParsingEngine

class TestTransactionParsingEngine(unittest.TestCase):
    def setUp(self):
        self.engine = TransactionParsingEngine()

    def test_mask_pii(self):
        log1 = "Alert: Your A/C XXXXX1234 has been debited by Rs. 450.00 via UPI to VPA swiggy@oksbi on 18-05-26."
        log2 = "Txn paid: Rs.1,200.00 from HDFC Bank A/C 9876 on 18/05/26 to Zomato via UPI."
        log3 = "CRDT: INR 5,000.00 received in A/C XXXXX5678 via UPI from ramesh@okaxis on 18May26."

        masked1 = self.engine._mask_pii(log1)
        self.assertIn("A/C ***", masked1)
        self.assertNotIn("XXXXX1234", masked1)
        self.assertIn("***@oksbi", masked1)
        self.assertNotIn("swiggy@oksbi", masked1)

        masked2 = self.engine._mask_pii(log2)
        self.assertIn("A/C ***", masked2)
        self.assertNotIn("9876", masked2)

        masked3 = self.engine._mask_pii(log3)
        self.assertIn("A/C ***", masked3)
        self.assertNotIn("XXXXX5678", masked3)
        self.assertIn("***@okaxis", masked3)
        self.assertNotIn("ramesh@okaxis", masked3)

    def test_process_raw_notification_masks_payload(self):
        log = "Alert: Your A/C XXXXX1234 has been debited by Rs. 450.00 via UPI to VPA swiggy@oksbi on 18-05-26."
        result = self.engine.process_raw_notification(log)

        self.assertIn("A/C ***", result["raw_payload"])
        self.assertNotIn("XXXXX1234", result["raw_payload"])
        self.assertIn("***@oksbi", result["raw_payload"])
        self.assertNotIn("swiggy@oksbi", result["raw_payload"])

        # Check transaction parsing is unaffected
        self.assertIsNotNone(result["transaction"])
        self.assertEqual(result["transaction"]["account_id"], "bank_ac_XXXXX1234")
        self.assertEqual(result["transaction"]["payee"], "swiggy@oksbi")
        self.assertEqual(result["transaction"]["amount_paise"], -45000)

if __name__ == '__main__':
    unittest.main()
