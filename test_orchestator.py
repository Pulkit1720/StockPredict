import pytest
from sqlmodel import Session, SQLModel, create_engine, select
from unittest.mock import AsyncMock, patch

from app.services.market_data_orchestrator import ensure_signals_async, today_ny
from app.models.portfolio import SignalSnapshot
from app.schemas.signals import NormalizedSignals

engine = create_engine("sqlite:///:memory:")

@pytest.fixture
def session():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s
    SQLModel.metadata.drop_all(engine)

@pytest.mark.asyncio
@patch("app.services.market_data_orchestrator.fetch_yfinance_signals", new_callable=AsyncMock)
async def test_ensure_signals_async_fetches_new(mock_fetch, session):
    """Test that the orchestrator fetches new signals when none are cached."""
    mock_fetch.return_value = NormalizedSignals(
        ticker="AAPL", source="yfinance", last_price=150.0, prev_close=145.0
    )
    
    ticker_rows = [("AAPL", None)]
    results = await ensure_signals_async(session, ticker_rows)
    
    assert ("AAPL", "yfinance") in results
    assert results[("AAPL", "yfinance")].last_price == 150.0
    
    # Ensure it was saved to the DB
    cached = session.exec(select(SignalSnapshot)).all()
    assert len(cached) == 1
    assert cached[0].ticker == "AAPL"

@pytest.mark.asyncio
async def test_ensure_signals_async_uses_cache(session):
    """Test that the orchestrator skips fetching if data exists for today."""
    # Pre-populate the DB for today
    sig = NormalizedSignals(ticker="MSFT", source="yfinance", last_price=300.0)
    snap = SignalSnapshot(
        ticker="MSFT", source="yfinance", snapshot_date=today_ny(), data_json=sig.model_dump_json()
    )
    session.add(snap)
    session.commit()
    
    # We don't mock fetch_yfinance_signals. If it tries to fetch, it will hit the network and/or fail.
    # Because it's cached, it shouldn't attempt to fetch.
    results = await ensure_signals_async(session, [("MSFT", None)])
    assert results[("MSFT", "yfinance")].last_price == 300.0