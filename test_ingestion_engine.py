import pytest
from ingestion_engine import TransactionParsingEngine

def test_auto_categorize_fallback():
    """
    Test that an unknown payee correctly falls back to 'unassigned_variable_expense'.
    """
    engine = TransactionParsingEngine()

    # Pass a string payload that does not match any keywords in the routing matrix
    payee = "Unknown Payee"
    result = engine._auto_categorize(payee)

    assert result == "unassigned_variable_expense"
