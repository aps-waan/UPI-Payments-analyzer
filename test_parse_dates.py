import unittest
import sys
from ingestion_engine import TransactionParsingEngine

class TestDateParsing(unittest.TestCase):
    def setUp(self):
        self.engine = TransactionParsingEngine()

    def test_original_functionality_preserved(self):
        logs = [
            "Alert: Your A/C XXXXX1234 has been debited by Rs. 450.00 via UPI to VPA swiggy@oksbi on 18-05-26. Info: UTI-613892. -SBI",
            "Txn paid: Rs.1,200.00 from HDFC Bank A/C 9876 on 18/05/26 to Zomato via UPI. Ref: 6129304.",
            "CRDT: INR 5,000.00 received in A/C XXXXX5678 via UPI from ramesh@okaxis on 18May26."
        ]

        results = [self.engine.process_raw_notification(log) for log in logs]

        self.assertEqual(results[0]["parsing_status"], "success")
        self.assertEqual(results[0]["transaction"]["transaction_date"], "2026-05-18 00:00:00")

        self.assertEqual(results[1]["parsing_status"], "success")
        self.assertEqual(results[1]["transaction"]["transaction_date"], "2026-05-18 00:00:00")

        self.assertEqual(results[2]["parsing_status"], "success")
        self.assertEqual(results[2]["transaction"]["transaction_date"], "2026-05-18 00:00:00")

    def test_fallback(self):
        # We also need to test fallback
        self.assertTrue(self.engine._normalize_date("bad-date").startswith("20"))

if __name__ == '__main__':
    unittest.main()
