from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlmodel import Session, select

from app.models.db import get_session
from app.models.portfolio import Holding, Portfolio
from app.schemas.portfolio import HoldingRead
from app.services.portfolio_ingest import parse_portfolio_csv

router = APIRouter()


def get_or_create_default_portfolio(session: Session) -> Portfolio:
    p = session.exec(select(Portfolio).where(Portfolio.is_active == True)).first()  # noqa: E712
    if p:
        return p
    p = Portfolio(name="default")
    session.add(p)
    session.commit()
    session.refresh(p)
    return p


@router.post("/upload")
async def upload_portfolio(file: UploadFile = File(...), session: Session = Depends(get_session)):
    raw = await file.read()
    try:
        holdings = parse_portfolio_csv(raw)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    p = get_or_create_default_portfolio(session)
    for h in session.exec(select(Holding).where(Holding.portfolio_id == p.id)).all():
        session.delete(h)
    session.commit()
    for h in holdings:
        session.add(
            Holding(
                portfolio_id=p.id,
                ticker=h.ticker,
                shares=h.shares,
                avg_buy_price=h.avg_buy_price,
                exchange=h.exchange,
                currency=h.currency,
            )
        )
    session.commit()
    return {"portfolio_id": p.id, "rows": len(holdings)}


@router.get("/latest")
def latest_portfolio(session: Session = Depends(get_session)):
    p = get_or_create_default_portfolio(session)
    hs = session.exec(select(Holding).where(Holding.portfolio_id == p.id)).all()
    return {
        "portfolio_id": p.id,
        "holdings": [
            HoldingRead(
                ticker=h.ticker,
                shares=h.shares,
                avg_buy_price=h.avg_buy_price,
                exchange=h.exchange,
                currency=h.currency,
            ).model_dump()
            for h in hs
        ],
    }
