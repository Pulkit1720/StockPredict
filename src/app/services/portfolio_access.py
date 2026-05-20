"""Per-user portfolio resolution for multi-tenant data isolation."""

from __future__ import annotations

from sqlmodel import Session, select

from app.models.portfolio import Portfolio


def get_user_portfolio(session: Session, user_id: int) -> Portfolio:
    """Return the active portfolio for a user, creating a default one if needed."""
    stmt = (
        select(Portfolio)
        .where(Portfolio.user_id == user_id)
        .where(Portfolio.is_active == True)  # noqa: E712
    )
    p = session.exec(stmt).first()
    if p:
        return p
    p = Portfolio(name="default", user_id=user_id, is_active=True)
    session.add(p)
    session.commit()
    session.refresh(p)
    return p
