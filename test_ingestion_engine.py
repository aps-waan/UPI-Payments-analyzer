import unittest
from unittest.mock import patch
from ingestion_engine import TransactionParsingEngine

class TestTransactionParsingEngine(unittest.TestCase):
    def setUp(self):
        self.engine = TransactionParsingEngine()

    @patch('uuid.uuid4')
    def test_process_sbi(self, mock_uuid):
        mock_uuid.side_effect = ['log-id-sbi', 'txn-id-sbi']
        log = "Alert: Your A/C XXXXX1234 has been debited by Rs. 450.00 via UPI to VPA swiggy@oksbi on 18-05-26. Info: UTI-613892. -SBI"

        result = self.engine.process_raw_notification(log)

        expected = {
            "log_id": "log-id-sbi",
            "raw_payload": log,
            "parsing_status": "success",
            "transaction": {
                "id": "txn-id-sbi",
                "account_id": "bank_ac_XXXXX1234",
                "category_id": "food_dining",
                "raw_log_id": "log-id-sbi",
                "amount_paise": -45000,
                "payee": "swiggy@oksbi",
                "notes": "Automated capture via regex parser matching SBI pipeline.",
                "status": "pending",
                "transaction_date": "2026-05-18 00:00:00"
            },
            "error_log": None
        }
        self.assertEqual(result, expected)

    @patch('uuid.uuid4')
    def test_process_hdfc(self, mock_uuid):
        mock_uuid.side_effect = ['log-id-hdfc', 'txn-id-hdfc']
        log = "Txn paid: Rs.1,200.00 from HDFC Bank A/C 9876 on 18/05/26 to Zomato via UPI. Ref: 6129304."

        result = self.engine.process_raw_notification(log)

        expected = {
            "log_id": "log-id-hdfc",
            "raw_payload": log,
            "parsing_status": "success",
            "transaction": {
                "id": "txn-id-hdfc",
                "account_id": "bank_ac_9876",
                "category_id": "food_dining",
                "raw_log_id": "log-id-hdfc",
                "amount_paise": -120000,
                "payee": "Zomato",
                "notes": "Automated capture via regex parser matching HDFC pipeline.",
                "status": "pending",
                "transaction_date": "2026-05-18 00:00:00"
            },
            "error_log": None
        }
        self.assertEqual(result, expected)

    @patch('uuid.uuid4')
    def test_process_icici(self, mock_uuid):
        mock_uuid.side_effect = ['log-id-icici', 'txn-id-icici']
        log = "CRDT: INR 5,000.00 received in A/C XXXXX5678 via UPI from ramesh@okaxis on 18May26."

        result = self.engine.process_raw_notification(log)

        expected = {
            "log_id": "log-id-icici",
            "raw_payload": log,
            "parsing_status": "success",
            "transaction": {
                "id": "txn-id-icici",
                "account_id": "bank_ac_XXXXX5678",
                "category_id": "unassigned_variable_expense",
                "raw_log_id": "log-id-icici",
                "amount_paise": 500000,
                "payee": "ramesh@okaxis",
                "notes": "Automated capture via regex parser matching ICICI pipeline.",
                "status": "pending",
                "transaction_date": "2026-05-18 00:00:00"
            },
            "error_log": None
        }
        self.assertEqual(result, expected)

    @patch('uuid.uuid4')
    def test_process_unrecognized_format(self, mock_uuid):
        mock_uuid.return_value = 'log-id-unrecognized'
        log = "This is a random text message that does not match any bank format."

        result = self.engine.process_raw_notification(log)

        expected = {
            "log_id": "log-id-unrecognized",
            "raw_payload": log,
            "parsing_status": "failed",
            "transaction": None,
            "error_log": "No structural regex matched the notification template layout."
        }
        self.assertEqual(result, expected)

if __name__ == '__main__':
    unittest.main()
