from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlmodel import Session, select

from app.models.db import get_session
from app.models.portfolio import Holding, Portfolio
from app.services.market_data_orchestrator import ensure_signals_async
from app.services.recommendation import build_recommendation_run, latest_recommendation_bundle

router = APIRouter()


class RunBody(BaseModel):
    portfolio_id: Optional[int] = None


@router.post("/run")
async def run_pipeline(body: Optional[RunBody] = None, session: Session = Depends(get_session)):
    body = body or RunBody()
    pid = body.portfolio_id
    if pid is None:
        p = session.exec(select(Portfolio).where(Portfolio.is_active == True)).first()  # noqa: E712
        if not p:
            raise HTTPException(status_code=400, detail="No portfolio uploaded yet.")
        pid = p.id
    holdings = session.exec(select(Holding).where(Holding.portfolio_id == pid)).all()
    if not holdings:
        raise HTTPException(status_code=400, detail="Portfolio has no holdings.")
    rows = [(h.ticker, h.exchange) for h in holdings]
    await ensure_signals_async(session, rows)
    run = await build_recommendation_run(session, pid)
    return {"run_id": run.id, "summary": run.summary_text}


@router.get("/latest")
def get_latest(portfolio_id: Optional[int] = Query(None), session: Session = Depends(get_session)):
    pid = portfolio_id
    if pid is None:
        p = session.exec(select(Portfolio).where(Portfolio.is_active == True)).first()  # noqa: E712
        if not p:
            raise HTTPException(status_code=404, detail="No portfolio found.")
        pid = p.id
    bundle = latest_recommendation_bundle(session, pid)
    if not bundle:
        raise HTTPException(status_code=404, detail="No recommendations yet.")
    return bundle
