from typing import Optional

from pydantic import BaseModel, Field


class NormalizedSignals(BaseModel):
    """Structured market signals consumed by the recommendation engine."""

    ticker: str
    source: str = Field(description="Data provider id, e.g. yfinance")
    last_price: Optional[float] = None
    prev_close: Optional[float] = None
    day_change_pct: Optional[float] = None
    volume: Optional[int] = None
    fifty_two_week_high: Optional[float] = None
    fifty_two_week_low: Optional[float] = None
    sector: Optional[str] = None
    beta: Optional[float] = None
    analyst_consensus: Optional[str] = None
    news_headline_sample: Optional[str] = None
    ai_risk_summary: Optional[str] = None
    ai_sentiment_score: Optional[float] = Field(
        default=None,
        description="LLM sentiment estimate in [-1.0, 1.0] from recent headlines.",
    )
    data_unavailable: bool = False
    error: Optional[str] = None