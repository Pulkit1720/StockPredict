import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from sqlmodel import Session, SQLModel, create_engine

from stock_predictor.states.portfolio_state import PortfolioState
from stock_predictor.states.auth_state import AuthState
from stock_predictor.models.portfolio_columns import normalize_row
from app.models.portfolio import Portfolio, Holding
from app.models.user import User
from app.auth import hash_password
from app.services.portfolio_access import get_user_portfolio

# Create a local mock engine for state tests
sqlite_url = "sqlite:///:memory:"
mock_engine = create_engine(sqlite_url)

@pytest.fixture(autouse=True)
def setup_db():
    """Ensure a clean DB for the State methods that use app.models.db.engine."""
    with patch("stock_predictor.states.portfolio_state.engine", mock_engine):
        SQLModel.metadata.create_all(mock_engine)
        with Session(mock_engine) as session:
            u = User(
                username="testuser",
                email="test@example.com",
                hashed_password=hash_password("testpass"),
            )
            session.add(u)
            session.commit()
            session.refresh(u)
            get_user_portfolio(session, u.id)
        yield
        SQLModel.metadata.drop_all(mock_engine)


@pytest.fixture
def logged_in_user_id():
    return 1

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

@pytest.mark.asyncio
async def test_portfolio_state_sync_to_database(logged_in_user_id):
    """Covers DB synchronization in portfolio_state.py"""
    state = PortfolioState()
    state.portfolio_table = [
        {"ticker": "TSLA", "shares": 2.0, "avg_buy_price": 250.0, "exchange": None, "currency": "USD"}
    ]

    async def _require_user_id(self):
        return logged_in_user_id

    with patch.object(PortfolioState, "_require_user_id", _require_user_id):
        async for _ in state.sync_to_database():
            pass
    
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