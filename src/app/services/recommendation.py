"""Rule-based recommendation run from stored ``SignalSnapshot`` rows.

``build_recommendation_run`` reads today's snapshots for a portfolio's holdings,
scores each line with simple momentum / P/L heuristics, writes a
``RecommendationRun`` plus ``RecommendationItem`` rows, and returns the run.
"""

from typing import Any, Dict, List, Optional, Tuple

from sqlmodel import Session, select

from app.models.portfolio import Holding, SignalSnapshot
from app.models.recommendation import RecommendationItem, RecommendationRun
from app.schemas.signals import NormalizedSignals
from app.services.market_data_orchestrator import today_ny


def _score_from_signals(sig: NormalizedSignals, avg_buy: float) -> Tuple[str, str]:
    if sig.data_unavailable:
        return "Hold", "Data Unavailable: no reliable quote from yfinance for this row."

    if sig.error:
        return "Hold", f"Data issue ({sig.source}): {sig.error}"

    parts: List[str] = []
    action = "Hold"
    pct = sig.day_change_pct
    last = sig.last_price

    if pct is not None:
        if pct <= -3.0:
            action = "Sell"
            parts.append(f"Daily move {pct:.2f}% suggests elevated near-term downside risk.")
        elif pct >= 3.0:
            action = "Buy"
            parts.append(f"Daily move +{pct:.2f}% shows strong momentum.")
        else:
            parts.append(f"Daily move {pct:+.2f}% is within a neutral band.")

    if last is not None and avg_buy > 0:
        unrealized = (last - avg_buy) / avg_buy * 100.0
        parts.append(f"Unrealized P/L vs cost basis: {unrealized:+.2f}%.")
        if unrealized <= -15.0 and action != "Sell":
            parts.append("Position is meaningfully underwater; review risk tolerance before adding.")
        if unrealized >= 15.0 and action == "Buy":
            parts.append("Already extended vs cost basis; consider trimming instead of chasing.")

    rationale = " ".join(parts) if parts else "Insufficient signal detail; defaulting to Hold."
    return action, rationale


def build_recommendation_run(session: Session, portfolio_id: int, *, source: str = "yfinance") -> RecommendationRun:
    holdings = session.exec(select(Holding).where(Holding.portfolio_id == portfolio_id)).all()
    d = today_ny()

    run = RecommendationRun(portfolio_id=portfolio_id, summary_text="")
    session.add(run)
    session.commit()
    session.refresh(run)

    for h in holdings:
        stmt = (
            select(SignalSnapshot)
            .where(SignalSnapshot.ticker == h.ticker)
            .where(SignalSnapshot.snapshot_date == d)
            .where(SignalSnapshot.source == source)
        )
        row = session.exec(stmt).first()
        if not row:
            action, rationale = "Hold", "No snapshot for today yet; default Hold."
        else:
            sig = NormalizedSignals.model_validate_json(row.data_json)
            action, rationale = _score_from_signals(sig, h.avg_buy_price)

        item = RecommendationItem(run_id=run.id, ticker=h.ticker, action=action, rationale=rationale)
        session.add(item)

    counts: Dict[str, int] = {}
    items = session.exec(select(RecommendationItem).where(RecommendationItem.run_id == run.id)).all()
    for i in items:
        counts[i.action] = counts.get(i.action, 0) + 1

    narrative = (
        f"Portfolio scan ({d.isoformat()}): "
        + ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        + ". This is a rules-based mechanical summary, not personalized investment advice."
    )
    run.summary_text = narrative
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def latest_recommendation_bundle(session: Session, portfolio_id: int) -> Optional[Dict[str, Any]]:
    stmt = select(RecommendationRun).where(RecommendationRun.portfolio_id == portfolio_id)
    runs = session.exec(stmt).all()
    if not runs:
        return None
    run = max(runs, key=lambda r: r.created_at)
    items = session.exec(select(RecommendationItem).where(RecommendationItem.run_id == run.id)).all()
    return {
        "run_id": run.id,
        "created_at": run.created_at.isoformat(),
        "summary_text": run.summary_text,
        "items": [
            {"ticker": i.ticker, "action": i.action, "rationale": i.rationale} for i in items
        ],
    }
