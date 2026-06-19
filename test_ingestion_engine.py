import datetime
from unittest.mock import patch
from ingestion_engine import TransactionParsingEngine

def test_normalize_date_valid_formats():
    engine = TransactionParsingEngine()

    # Test %d-%m-%y
    assert engine._normalize_date("18-05-26") == "2026-05-18 00:00:00"

    # Test %d/%m/%y
    assert engine._normalize_date("18/05/26") == "2026-05-18 00:00:00"

    # Test %d%b%y
    assert engine._normalize_date("18May26") == "2026-05-18 00:00:00"

@patch('ingestion_engine.datetime')
def test_normalize_date_invalid_fallback(mock_datetime):
    engine = TransactionParsingEngine()

    # Mock strptime to always raise ValueError
    mock_datetime.strptime.side_effect = ValueError

    # Mock datetime.now() to return a specific fixed datetime
    mock_now = datetime.datetime(2023, 10, 15, 12, 30, 45)
    mock_datetime.now.return_value = mock_now

    result = engine._normalize_date("invalid_date_string")

    assert result == "2023-10-15 12:30:45"
    mock_datetime.now.assert_called_once()
