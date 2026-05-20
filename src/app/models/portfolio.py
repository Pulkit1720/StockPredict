from datetime import date, datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class Portfolio(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = "default"
    user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True


class Holding(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    portfolio_id: int = Field(foreign_key="portfolio.id", index=True)
    ticker: str = Field(index=True)
    shares: float
    avg_buy_price: float
    exchange: Optional[str] = Field(default=None, description="TSX / TSXV hint for Yahoo symbol mapping")
    currency: Optional[str] = Field(default=None, max_length=8, description="ISO currency hint, e.g. USD")


class SignalSnapshot(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    ticker: str = Field(index=True)
    source: str = Field(index=True)
    snapshot_date: date = Field(index=True)
    data_json: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
