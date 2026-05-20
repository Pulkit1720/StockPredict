# tests/test_db_services.py
from unittest.mock import AsyncMock, patch

import pytest
from sqlmodel import select

from app.models.portfolio import Holding, Portfolio, SignalSnapshot
from app.models.recommendation import RecommendationItem
from app.schemas.signals import NormalizedSignals
from app.services.market_data_orchestrator import today_ny
from app.services.recommendation import build_recommendation_run


@pytest.mark.asyncio
@patch("app.services.recommendation.generate_portfolio_risk_report_groq", new_callable=AsyncMock)
async def test_build_recommendation_run(mock_cro, session):
    mock_cro.return_value = (
        "## CRO\n\nFirst paragraph on risk.\n\nSecond paragraph on hedging.",
        '{"holdings": []}',
    )

    p = Portfolio(name="test_portfolio", is_active=True)
    session.add(p)
    session.commit()

    h = Holding(portfolio_id=p.id, ticker="TSLA", shares=10, avg_buy_price=200.0)
    session.add(h)

    mock_signal = NormalizedSignals(
        ticker="TSLA",
        source="yfinance",
        last_price=250.0,
        prev_close=240.0,
        day_change_pct=4.16,
    )
    snap = SignalSnapshot(
        ticker="TSLA",
        source="yfinance",
        snapshot_date=today_ny(),
        data_json=mock_signal.model_dump_json(),
    )
    session.add(snap)
    session.commit()

    run = await build_recommendation_run(session, p.id)

    assert run is not None
    assert "## CRO" in run.summary_text

    items = session.exec(select(RecommendationItem).where(RecommendationItem.run_id == run.id)).all()

    assert len(items) == 1
    assert items[0].ticker == "TSLA"
    assert items[0].action == "Buy"
    assert items[0].ai_risk_summary == ""
