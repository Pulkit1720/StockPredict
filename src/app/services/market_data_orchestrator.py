"""Concurrent yfinance fetches and ``SignalSnapshot`` persistence for a trading day.

``ensure_signals_async`` is the main entry: given portfolio tickers (and optional
exchange hints), it deduplicates Yahoo symbols, rate-limits parallel fetches,
and upserts one row per symbol per NY calendar ``as_of`` date.
"""

from __future__ import annotations
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from sqlmodel import Session, select

from app.models.portfolio import SignalSnapshot
from app.schemas.signals import NormalizedSignals
from app.services.yfinance_market_data import SOURCE_ID, fetch_yfinance_signals, format_yahoo_ticker

NY = ZoneInfo("America/New_York")


def today_ny() -> date:
    return datetime.now(NY).date()


async def ensure_signals_async(
    session: Session,
    ticker_rows: List[Tuple[str, Optional[str]]],
    *,
    max_concurrent: int = 4,
) -> Dict[Tuple[str, str], NormalizedSignals]:
    """
    Load (or reuse cached) yfinance snapshots for today's NY calendar date.

    ``ticker_rows`` is ``(portfolio_ticker, optional_exchange_hint)`` per holding.
    """
    d = today_ny()
    unique: Dict[Tuple[str, Optional[str]], None] = {}
    for t, ex in ticker_rows:
        tu = (t or "").strip().upper()
        if not tu:
            continue
        unique[(tu, ex)] = None
    ordered = sorted(unique.keys(), key=lambda x: x[0])

    cached: Dict[Tuple[str, str], NormalizedSignals] = {}
    pending: List[Tuple[str, Optional[str]]] = []

    for tu, ex in ordered:
        stmt = (
            select(SignalSnapshot)
            .where(SignalSnapshot.ticker == tu)
            .where(SignalSnapshot.source == SOURCE_ID)
            .where(SignalSnapshot.snapshot_date == d)
        )
        row = session.exec(stmt).first()
        if row:
            cached[(tu, SOURCE_ID)] = NormalizedSignals.model_validate_json(row.data_json)
        else:
            pending.append((tu, ex))

    sem = asyncio.Semaphore(max_concurrent)

    async def fetch_one(tu: str, ex: Optional[str]) -> Tuple[str, str, NormalizedSignals]:
        ysym = format_yahoo_ticker(tu, ex)
        async with sem:
            sig = await asyncio.to_thread(fetch_yfinance_signals, tu, ysym)
        return tu, SOURCE_ID, sig

    new_results = await asyncio.gather(*[fetch_one(tu, ex) for tu, ex in pending]) if pending else []

    for tu, source_id, sig in new_results:
        session.add(
            SignalSnapshot(
                ticker=tu,
                source=source_id,
                snapshot_date=d,
                data_json=sig.model_dump_json(),
            )
        )
    if new_results:
        session.commit()
        for tu, source_id, sig in new_results:
            cached[(tu, source_id)] = sig

    return cached
