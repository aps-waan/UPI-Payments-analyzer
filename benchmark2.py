import time
from datetime import datetime
from ingestion_engine import TransactionParsingEngine

class FastTransactionParsingEngine(TransactionParsingEngine):
    def _normalize_date(self, date_str: str, bank_name: str = None) -> str:
        date_str = date_str.strip()

        # Fast path parsing using string slicing to avoid strptime overhead
        try:
            if bank_name == "SBI" and len(date_str) == 8 and date_str[2] == '-' and date_str[5] == '-':
                return f"20{date_str[6:8]}-{date_str[3:5]}-{date_str[0:2]} 00:00:00"
            elif bank_name == "HDFC" and len(date_str) == 8 and date_str[2] == '/' and date_str[5] == '/':
                return f"20{date_str[6:8]}-{date_str[3:5]}-{date_str[0:2]} 00:00:00"
            elif bank_name == "ICICI" and len(date_str) == 7:
                month_map = {
                    "jan": "01", "feb": "02", "mar": "03", "apr": "04",
                    "may": "05", "jun": "06", "jul": "07", "aug": "08",
                    "sep": "09", "oct": "10", "nov": "11", "dec": "12"
                }
                month_str = date_str[2:5].lower()
                if month_str in month_map:
                    return f"20{date_str[5:7]}-{month_map[month_str]}-{date_str[0:2]} 00:00:00"
        except Exception:
            pass

        bank_formats = {
            "SBI": "%d-%m-%y",
            "HDFC": "%d/%m/%y",
            "ICICI": "%d%b%y"
        }

        if bank_name in bank_formats:
            try:
                dt = datetime.strptime(date_str, bank_formats[bank_name])
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                pass

        formats = ["%d-%m-%y", "%d/%m/%y", "%d%b%y"]
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def process_raw_notification(self, raw_text: str) -> dict:
        import uuid
        log_id = str(uuid.uuid4())
        result = {
            "log_id": log_id,
            "raw_payload": raw_text,
            "parsing_status": "failed",
            "transaction": None,
            "error_log": None
        }

        matched_bank = None
        match_obj = None

        for bank_name, pattern in self.patterns.items():
            m = pattern.search(raw_text)
            if m:
                matched_bank = bank_name
                match_obj = m
                break

        if not match_obj:
            return result

        try:
            gd = match_obj.groupdict()

            raw_amt = self._normalize_amount(gd["amount"])
            direction = self._normalize_direction(gd["direction"])

            final_amount_paise = -raw_amt if direction == "debit" else raw_amt

            clean_payee = gd["payee"].strip()
            assigned_category = self._auto_categorize(clean_payee)
            iso_date = self._normalize_date(gd["date"], matched_bank)

            result["parsing_status"] = "success"
        except Exception as e:
            result["parsing_status"] = "failed"

        return result

def benchmark():
    engine = FastTransactionParsingEngine()
    logs = [
        "Alert: Your A/C XXXXX1234 has been debited by Rs. 450.00 via UPI to VPA swiggy@oksbi on 18-05-26. Info: UTI-613892. -SBI",
        "Txn paid: Rs.1,200.00 from HDFC Bank A/C 9876 on 18/05/26 to Zomato via UPI. Ref: 6129304.",
        "CRDT: INR 5,000.00 received in A/C XXXXX5678 via UPI from ramesh@okaxis on 18May26."
    ]

    # Pre-warm
    for _ in range(100):
        for log in logs:
            engine.process_raw_notification(log)

    start_time = time.time()
    for _ in range(10000):
        for log in logs:
            engine.process_raw_notification(log)
    end_time = time.time()

    print(f"Time taken: {end_time - start_time:.4f} seconds")

if __name__ == "__main__":
    benchmark()
