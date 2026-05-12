import pytest
from unittest.mock import patch, MagicMock
from sqlmodel import Session, SQLModel, create_engine

from stock_predictor.states.portfolio_state import PortfolioState
from stock_predictor.models.portfolio_columns import normalize_row
from app.models.portfolio import Portfolio, Holding

# Create a local mock engine for state tests
sqlite_url = "sqlite:///:memory:"
mock_engine = create_engine(sqlite_url)

@pytest.fixture(autouse=True)
def setup_db():
    """Ensure a clean DB for the State methods that use app.models.db.engine."""
    with patch("stock_predictor.states.portfolio_state.engine", mock_engine):
        SQLModel.metadata.create_all(mock_engine)
        yield
        SQLModel.metadata.drop_all(mock_engine)

def test_normalize_row():
    """Covers stock_predictor/models/portfolio_columns.py"""
    raw_row = {
        "ticker": " aapl ",
        "shares": "10",
        "avg_buy_price": "150.5",
        "exchange": "  ",
        "currency": None
    }
    cleaned = normalize_row(raw_row)
    assert cleaned["ticker"] == "AAPL"
    assert cleaned["shares"] == 10.0
    assert cleaned["avg_buy_price"] == 150.5
    assert cleaned["exchange"] is None
    assert cleaned["currency"] == "USD"

def test_portfolio_state_manual_add():
    """Covers manual additions in portfolio_state.py"""
    state = PortfolioState()
    state.set_form_ticker("MSFT")
    state.set_form_shares("5")
    state.set_form_avg("300")
    
    events = list(state.add_manual_row())
    
    assert len(state.portfolio_table) == 1
    assert state.portfolio_table[0]["ticker"] == "MSFT"
    assert state.form_ticker == "" # Should reset
    assert events[0].name == "toast.success"

def test_portfolio_state_sync_to_database():
    """Covers DB synchronization in portfolio_state.py"""
    state = PortfolioState()
    state.portfolio_table = [
        {"ticker": "TSLA", "shares": 2.0, "avg_buy_price": 250.0, "exchange": None, "currency": "USD"}
    ]
    
    # Run the sync generator
    list(state.sync_to_database())
    
    # Verify it hit the DB
    with Session(mock_engine) as session:
        holdings = session.query(Holding).all()
        assert len(holdings) == 1
        assert holdings[0].ticker == "TSLA"

def test_portfolio_state_clear():
    """Covers clear_portfolio in portfolio_state.py"""
    state = PortfolioState()
    state.portfolio_table = [{"ticker": "TSLA"}]
    state.clear_portfolio()
    assert len(state.portfolio_table) == 0