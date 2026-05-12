from pydantic import ValidationError
import pytest

from app.services.portfolio_ingest import parse_portfolio_csv


def test_parse_sample_csv():
    raw = b"Ticker,Shares,Average Buy Price\nAAPL,10,150.25\n"
    rows = parse_portfolio_csv(raw)
    assert len(rows) == 1
    assert rows[0].ticker == "AAPL"
    assert rows[0].shares == 10
    assert rows[0].avg_buy_price == 150.25
    assert rows[0].exchange is None
    assert rows[0].currency is None


def test_parse_missing_column():
    raw = b"Ticker,Shares\nAAPL,10\n"
    with pytest.raises(ValueError, match="Missing columns"):
        parse_portfolio_csv(raw)


def test_parse_with_exchange_column():
    raw = b"ticker,shares,avg_buy_price,exchange\nSCD,100,0.5,TSXV\n"
    rows = parse_portfolio_csv(raw)
    assert rows[0].ticker == "SCD"
    assert rows[0].exchange == "TSXV"


def test_parse_with_currency_column():
    raw = b"ticker,shares,avg_buy_price,currency\nAAPL,1,100,CAD\n"
    rows = parse_portfolio_csv(raw)
    assert rows[0].currency == "CAD"


def test_parse_invalid_shares():
    raw = b"ticker,shares,avg_buy_price\nAAPL,0,1\n"
    with pytest.raises(ValidationError):
        parse_portfolio_csv(raw)
