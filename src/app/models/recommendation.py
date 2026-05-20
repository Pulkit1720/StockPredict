from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class RecommendationRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    portfolio_id: int = Field(foreign_key="portfolio.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    summary_text: str = ""


class RecommendationItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    run_id: int = Field(foreign_key="recommendationrun.id", index=True)
    ticker: str
    action: str
    rationale: str
    ai_risk_summary: str = ""
