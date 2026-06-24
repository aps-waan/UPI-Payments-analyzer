import pytest
from ingestion_engine import TransactionParsingEngine

def test_structural_matching_failure():
    """Test that a non-matching string correctly sets the parsing_status to failed
    and returns the expected error_log message."""
    engine = TransactionParsingEngine()

    # Pass an invalid string
    result = engine.process_raw_notification("Not a bank message")

    # Assert correct structure for result dictionary
    assert result["parsing_status"] == "failed"
    assert result["error_log"] == "No structural regex matched the notification template layout."
    assert result["transaction"] is None
