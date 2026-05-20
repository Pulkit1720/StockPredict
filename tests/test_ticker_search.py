from unittest.mock import MagicMock, patch

from app.services.ticker_search import search_tickers


def test_search_tickers_empty_query():
    assert search_tickers("") == []
    assert search_tickers("  ") == []


def test_search_tickers_fallback():
    out = search_tickers("AAP", max_results=3)
    assert len(out) >= 1
    assert any(r["symbol"] == "AAPL" for r in out)


@patch("yfinance.Search")
def test_search_tickers_yfinance(mock_search_cls):
    mock_search = MagicMock()
    mock_search.quotes = [
        {"symbol": "MSFT", "longname": "Microsoft Corporation", "exchDisp": "NASDAQ"},
    ]
    mock_search_cls.return_value = mock_search

    out = search_tickers("MSF", max_results=5)
    assert out == [{"symbol": "MSFT", "name": "Microsoft Corporation", "exchange": "NASDAQ"}]
