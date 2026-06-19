import time
from ingestion_engine import TransactionParsingEngine

def benchmark():
    engine = TransactionParsingEngine()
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
