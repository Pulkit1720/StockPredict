"""CLI entrypoint for cron / cloud scheduler (America/New_York in run_daily.sh)."""

from __future__ import annotations

import asyncio
import sys

from sqlmodel import Session, select

from app.models.db import engine, init_db
from app.models.portfolio import Holding, Portfolio
from app.models.recommendation import RecommendationRun
from app.services.market_data_orchestrator import ensure_signals_async
from app.services.recommendation import build_recommendation_run


def main() -> None:
    init_db()
    with Session(engine) as session:
        p = session.exec(select(Portfolio).where(Portfolio.is_active == True)).first()  # noqa: E712
        if not p:
            print("No active portfolio; exiting.", file=sys.stderr)
            sys.exit(1)
        holdings = session.exec(select(Holding).where(Holding.portfolio_id == p.id)).all()
        if not holdings:
            print("No holdings; exiting.", file=sys.stderr)
            sys.exit(1)
        rows = [(h.ticker, h.exchange) for h in holdings]

        async def _pipeline() -> RecommendationRun:
            await ensure_signals_async(session, rows)
            return await build_recommendation_run(session, p.id)

        run = asyncio.run(_pipeline())
        print(run.summary_text)


if __name__ == "__main__":
    main()
