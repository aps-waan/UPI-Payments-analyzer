import pytest
from ingestion_engine import TransactionParsingEngine

def test_normalize_direction_valid_debit():
    engine = TransactionParsingEngine()
    assert engine._normalize_direction("debited") == "debit"
    assert engine._normalize_direction("paid") == "debit"
    assert engine._normalize_direction("dbit") == "debit"
    assert engine._normalize_direction("DEBITED") == "debit"

def test_normalize_direction_valid_credit():
    engine = TransactionParsingEngine()
    assert engine._normalize_direction("credited") == "credit"
    assert engine._normalize_direction("received") == "credit"
    assert engine._normalize_direction("crdt") == "credit"
    assert engine._normalize_direction("RECEIVED") == "credit"

def test_normalize_direction_invalid():
    engine = TransactionParsingEngine()
    with pytest.raises(ValueError) as excinfo:
        engine._normalize_direction("unknown")
    assert "Unknown movement direction string detected: unknown" in str(excinfo.value)
