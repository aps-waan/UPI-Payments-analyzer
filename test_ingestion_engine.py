import unittest
import re
from ingestion_engine import TransactionParsingEngine

class TestTransactionParsingEngine(unittest.TestCase):
    def setUp(self):
        self.engine = TransactionParsingEngine()

    def test_happy_path_sbi(self):
        log = "Alert: Your A/C XXXXX1234 has been debited by Rs. 450.00 via UPI to VPA swiggy@oksbi on 18-05-26. Info: UTI-613892. -SBI"
        result = self.engine.process_raw_notification(log)
        self.assertEqual(result["parsing_status"], "success")
        self.assertEqual(result["transaction"]["amount_paise"], -45000)
        self.assertEqual(result["transaction"]["payee"], "swiggy@oksbi")
        self.assertEqual(result["transaction"]["category_id"], "food_dining")

    def test_happy_path_hdfc(self):
        log = "Txn paid: Rs.1,200.00 from HDFC Bank A/C 9876 on 18/05/26 to Zomato via UPI. Ref: 6129304."
        result = self.engine.process_raw_notification(log)
        self.assertEqual(result["parsing_status"], "success")
        self.assertEqual(result["transaction"]["amount_paise"], -120000)
        self.assertEqual(result["transaction"]["payee"], "Zomato")
        self.assertEqual(result["transaction"]["category_id"], "food_dining")

    def test_happy_path_icici(self):
        log = "CRDT: INR 5,000.00 received in A/C XXXXX5678 via UPI from ramesh@okaxis on 18May26."
        result = self.engine.process_raw_notification(log)
        self.assertEqual(result["parsing_status"], "success")
        self.assertEqual(result["transaction"]["amount_paise"], 500000)
        self.assertEqual(result["transaction"]["payee"], "ramesh@okaxis")
        self.assertEqual(result["transaction"]["category_id"], "unassigned_variable_expense")

    def test_process_raw_notification_exception_handling(self):
        # Inject a custom regex pattern that captures an invalid direction
        # We need a pattern that matches the whole string but captures 'invalid_dir' for direction
        self.engine.patterns["TEST_ERROR"] = re.compile(
            r"TEST\s+(?P<direction>invalid_dir)\s+(?P<amount>\d+\.\d{2})\s+(?P<ac_ref>\d+)\s+(?P<payee>\w+)\s+(?P<date>\d{2}-\d{2}-\d{2})"
        )
        log = "TEST invalid_dir 100.00 1234 payee 01-01-20"
        result = self.engine.process_raw_notification(log)

        self.assertEqual(result["parsing_status"], "failed")
        self.assertIn("Unknown movement direction string detected: invalid_dir", result["error_log"])

if __name__ == '__main__':
    unittest.main()
