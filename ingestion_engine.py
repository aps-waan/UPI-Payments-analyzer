import re
import uuid
import json
from datetime import datetime

class TransactionParsingEngine:
    def __init__(self):
        # Compiled absolute regex patterns for target bank layouts
        self.patterns = {
            "SBI": re.compile(
                r"Alert:\s+Your\s+A/C\s+(?P<ac_ref>XXXXX\d+|\w+\d+)\s+has\s+been\s+(?P<direction>debited|credited)\s+by\s+(?:Rs\.|INR)\s*(?P<amount>[\d,]+\.\d{2})\s+via\s+UPI\s+to\s+VPA\s+(?P<payee>\S+)\s+on\s+(?P<date>\d{2}-\d{2}-\d{2})",
                re.IGNORECASE
            ),
            "HDFC": re.compile(
                r"Txn\s+(?P<direction>paid|received):\s*(?:Rs\.|INR)\s*(?P<amount>[\d,]+\.\d{2})\s+from\s+.*?A/C\s+(?P<ac_ref>\d+)\s+on\s+(?P<date>\d{2}/\d{2}/\d{2})\s+to\s+(?P<payee>.*?)\s+via\s+UPI",
                re.IGNORECASE
            ),
            "ICICI": re.compile(
                r"(?P<direction>CRDT|DBIT):\s*(?:INR|Rs\.)\s*(?P<amount>[\d,]+\.\d{2})\s+(?:received\s+in|from)\s+A/C\s+(?P<ac_ref>XXXXX\d+|\d+)\s+via\s+UPI\s+(?:from|to)\s+(?P<payee>\S+)\s+on\s+(?P<date>\d{2}[a-zA-Z]{3}\d{2})",
                re.IGNORECASE
            )
        }

        # Explicit String Matching Map for Automatic Envelope Routing
        self.category_routing_matrix = {
            "food_dining": ["swiggy", "zomato", "blinkit", "zepto", "starbucks", "mcdonalds", "restnt"],
            "utilities_bills": ["jio", "airtel", "bescom", "uppcl", "netflix", "spotify"],
            "transportation": ["uber", "ola", "rapido", "irctc", "makemytrip", "fuel", "petroleum"],
            "shopping": ["amazon", "flipkart", "myntra", "meesho", "zara", "decathlon"]
        }

    def _normalize_amount(self, amount_str: str) -> int:
        """Removes commas and turns decimal currency into integer minor units (Paise)"""
        clean_str = amount_str.replace(",", "")
        return int(round(float(clean_str) * 100))

    def _normalize_direction(self, direction_str: str) -> str:
        """Standardizes multi-bank strings to outward (debit) or inward (credit) vectors"""
        d = direction_str.lower()
        if d in ['debited', 'paid', 'dbit']:
            return "debit"
        if d in ['credited', 'received', 'crdt']:
            return "credit"
        raise ValueError(f"Unknown movement direction string detected: {direction_str}")

    def _normalize_date(self, date_str: str, bank_name: str = None) -> str:
        """Parses arbitrary bank date formats and standardizes to ISO 8601"""
        date_str = date_str.strip()

        # Fast path parsing using string slicing for known bank formats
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

        # Fallback dictionary for known bank formats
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
                # If parsed successfully, return standard string representation
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue
        # Fallback to current time if conversion routines fail completely
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _auto_categorize(self, payee: str) -> str:
        """Matches extracted clean payee against lookup matrix to return category UUIDs"""
        payee_lower = payee.lower()
        for category_id, keywords in self.category_routing_matrix.items():
            if any(keyword in payee_lower for keyword in keywords):
                return category_id
        return "unassigned_variable_expense"

    def process_raw_notification(self, raw_text: str) -> dict:
        """Executes full parsing lifecycle on arbitrary incoming log strings"""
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

        # Determine structural origin of log via matching iterations
        for bank_name, pattern in self.patterns.items():
            m = pattern.search(raw_text)
            if m:
                matched_bank = bank_name
                match_obj = m
                break

        if not match_obj:
            result["error_log"] = "No structural regex matched the notification template layout."
            return result

        try:
            gd = match_obj.groupdict()

            # Extract and convert fields safely
            raw_amt = self._normalize_amount(gd["amount"])
            direction = self._normalize_direction(gd["direction"])

            # Map absolute negative values to outward flows
            final_amount_paise = -raw_amt if direction == "debit" else raw_amt

            clean_payee = gd["payee"].strip()
            assigned_category = self._auto_categorize(clean_payee)
            iso_date = self._normalize_date(gd["date"], matched_bank)

            result["parsing_status"] = "success"
            result["transaction"] = {
                "id": str(uuid.uuid4()),
                "account_id": f"bank_ac_{gd['ac_ref']}",
                "category_id": assigned_category,
                "raw_log_id": log_id,
                "amount_paise": final_amount_paise,
                "payee": clean_payee,
                "notes": f"Automated capture via regex parser matching {matched_bank} pipeline.",
                "status": "pending",
                "transaction_date": iso_date
            }
        except Exception as e:
            result["parsing_status"] = "failed"
            result["error_log"] = str(e)

        return result

# ==========================================
# VERIFICATION EXECUTION ON MOCK ENGINE INPUT DATA
# ==========================================
if __name__ == "__main__":
    engine = TransactionParsingEngine()

    mock_logs = [
        "Alert: Your A/C XXXXX1234 has been debited by Rs. 450.00 via UPI to VPA swiggy@oksbi on 18-05-26. Info: UTI-613892. -SBI",
        "Txn paid: Rs.1,200.00 from HDFC Bank A/C 9876 on 18/05/26 to Zomato via UPI. Ref: 6129304.",
        "CRDT: INR 5,000.00 received in A/C XXXXX5678 via UPI from ramesh@okaxis on 18May26."
    ]

    processed_outputs = [engine.process_raw_notification(log) for log in mock_logs]
    print(json.dumps(processed_outputs, indent=2))