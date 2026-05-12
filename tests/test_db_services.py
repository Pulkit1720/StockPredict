# tests/test_db_services.py
from datetime import datetime, date
from app.models.portfolio import Portfolio, Holding, SignalSnapshot
from app.schemas.signals import NormalizedSignals
from app.services.recommendation import build_recommendation_run
from app.services.market_data_orchestrator import today_ny

def test_build_recommendation_run(session):
    # 1. Setup mock database records
    p = Portfolio(name="test_portfolio", is_active=True)
    session.add(p)
    session.commit()

    h = Holding(portfolio_id=p.id, ticker="TSLA", shares=10, avg_buy_price=200.0)
    session.add(h)
    
    # Setup a mock signal for today
    mock_signal = NormalizedSignals(
        ticker="TSLA", 
        source="yfinance", 
        last_price=250.0, 
        prev_close=240.0, 
        day_change_pct=4.16
    )
    snap = SignalSnapshot(
        ticker="TSLA",
        source="yfinance",
        snapshot_date=today_ny(),
        data_json=mock_signal.model_dump_json()
    )
    session.add(snap)
    session.commit()

    # 2. Execute service logic
    run = build_recommendation_run(session, p.id)

    # 3. Assert outputs
    assert run is not None
    assert "Portfolio scan" in run.summary_text
    
    # Check created recommendation items
    items = run.recommendationitem_set if hasattr(run, 'recommendationitem_set') else []
    # If relationship isn't explicitly defined, we query it:
    from sqlmodel import select
    from app.models.recommendation import RecommendationItem
    items = session.exec(select(RecommendationItem).where(RecommendationItem.run_id == run.id)).all()
    
    assert len(items) == 1
    assert items[0].ticker == "TSLA"
    assert items[0].action == "Buy"  # Because day_change_pct > 3.0