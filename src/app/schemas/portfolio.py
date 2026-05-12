from typing import Any, Optional

import math

from pydantic import BaseModel, Field, field_validator


class Holding(BaseModel):
    ticker: str = Field(..., min_length=1, max_length=24)
    shares: float = Field(..., gt=0)
    avg_buy_price: float = Field(..., ge=0)
    exchange: Optional[str] = Field(
        default=None,
        description="Optional listing hint: TSX / TSXV etc. for Canadian Yahoo suffix mapping.",
    )
    currency: Optional[str] = Field(default=None, max_length=8, description="Optional ISO currency, e.g. USD")

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("exchange", mode="before")
    @classmethod
    def clean_exchange(cls, v: Any) -> Optional[str]:
        if v is None:
            return None
        if isinstance(v, float):
            if math.isnan(v):
                return None
        if isinstance(v, str) and not v.strip():
            return None
        return str(v).strip().upper()

    @field_validator("currency", mode="before")
    @classmethod
    def clean_currency(cls, v: Any) -> Optional[str]:
        if v is None:
            return None
        if isinstance(v, float):
            if math.isnan(v):
                return None
        if isinstance(v, str) and not v.strip():
            return None
        return str(v).strip().upper()


class HoldingRead(BaseModel):
    ticker: str
    shares: float
    avg_buy_price: float
    exchange: Optional[str] = None
    currency: Optional[str] = None
