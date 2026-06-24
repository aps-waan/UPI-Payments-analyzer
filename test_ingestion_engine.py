import unittest
from datetime import datetime
from ingestion_engine import TransactionParsingEngine

class TestTransactionParsingEngine(unittest.TestCase):
    def setUp(self):
        self.engine = TransactionParsingEngine()

    def test_normalize_amount(self):
        self.assertEqual(self.engine._normalize_amount("1,200.00"), 120000)
        self.assertEqual(self.engine._normalize_amount("450.00"), 45000)
        self.assertEqual(self.engine._normalize_amount("0.00"), 0)
        self.assertEqual(self.engine._normalize_amount("1,23,456.78"), 12345678)

    def test_normalize_direction(self):
        self.assertEqual(self.engine._normalize_direction("debited"), "debit")
        self.assertEqual(self.engine._normalize_direction("paid"), "debit")
        self.assertEqual(self.engine._normalize_direction("dbit"), "debit")
        self.assertEqual(self.engine._normalize_direction("credited"), "credit")
        self.assertEqual(self.engine._normalize_direction("received"), "credit")
        self.assertEqual(self.engine._normalize_direction("crdt"), "credit")
        with self.assertRaises(ValueError):
            self.engine._normalize_direction("unknown")

    def test_normalize_date(self):
        self.assertEqual(self.engine._normalize_date("18-05-26"), "2026-05-18 00:00:00")
        self.assertEqual(self.engine._normalize_date("18/05/26"), "2026-05-18 00:00:00")
        self.assertEqual(self.engine._normalize_date("18May26"), "2026-05-18 00:00:00")

    def test_auto_categorize(self):
        self.assertEqual(self.engine._auto_categorize("swiggy"), "food_dining")
        self.assertEqual(self.engine._auto_categorize("jio"), "utilities_bills")
        self.assertEqual(self.engine._auto_categorize("uber"), "transportation")
        self.assertEqual(self.engine._auto_categorize("amazon"), "shopping")
        self.assertEqual(self.engine._auto_categorize("unknown_merchant"), "unassigned_variable_expense")

    def test_process_raw_notification_success(self):
        sbi_log = "Alert: Your A/C XXXXX1234 has been debited by Rs. 450.00 via UPI to VPA swiggy@oksbi on 18-05-26. Info: UTI-613892. -SBI"
        sbi_res = self.engine.process_raw_notification(sbi_log)
        self.assertEqual(sbi_res["parsing_status"], "success")
        self.assertEqual(sbi_res["transaction"]["amount_paise"], -45000)
        self.assertEqual(sbi_res["transaction"]["payee"], "swiggy@oksbi")
        self.assertEqual(sbi_res["transaction"]["category_id"], "food_dining")

        hdfc_log = "Txn paid: Rs.1,200.00 from HDFC Bank A/C 9876 on 18/05/26 to Zomato via UPI. Ref: 6129304."
        hdfc_res = self.engine.process_raw_notification(hdfc_log)
        self.assertEqual(hdfc_res["parsing_status"], "success")
        self.assertEqual(hdfc_res["transaction"]["amount_paise"], -120000)
        self.assertEqual(hdfc_res["transaction"]["payee"], "Zomato")
        self.assertEqual(hdfc_res["transaction"]["category_id"], "food_dining")

        icici_log = "CRDT: INR 5,000.00 received in A/C XXXXX5678 via UPI from ramesh@okaxis on 18May26."
        icici_res = self.engine.process_raw_notification(icici_log)
        self.assertEqual(icici_res["parsing_status"], "success")
        self.assertEqual(icici_res["transaction"]["amount_paise"], 500000)
        self.assertEqual(icici_res["transaction"]["payee"], "ramesh@okaxis")
        self.assertEqual(icici_res["transaction"]["category_id"], "unassigned_variable_expense")

    def test_process_raw_notification_failure(self):
        bad_log = "This is not a valid bank SMS format."
        res = self.engine.process_raw_notification(bad_log)
        self.assertEqual(res["parsing_status"], "failed")
        self.assertEqual(res["error_log"], "No structural regex matched the notification template layout.")

if __name__ == "__main__":
    unittest.main()
