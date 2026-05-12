"""CSV → validated ``Holding`` list for API and Reflex ingest.

Column names are normalized (including human-friendly aliases); required fields
are validated via the Pydantic ``Holding`` schema before returning model rows.
"""

from io import BytesIO
from typing import List

import pandas as pd
from pydantic import TypeAdapter

from app.schemas.portfolio import Holding

REQUIRED = {"ticker", "shares", "avg_buy_price"}
_ALIASES = {
    "average buy price": "avg_buy_price",
    "avg price": "avg_buy_price",
    "cost basis": "avg_buy_price",
    "listing": "exchange",
    "market": "exchange",
    "ccy": "currency",
    "curr": "currency",
}


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    renamed = {}
    for c in df.columns:
        key = str(c).strip().lower()
        key = _ALIASES.get(key, key)
        renamed[c] = key
    return df.rename(columns=renamed)


def parse_portfolio_csv(file_bytes: bytes) -> List[Holding]:
    df = pd.read_csv(BytesIO(file_bytes))
    df = _normalize_columns(df)
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    cols = list(REQUIRED)
    if "exchange" in df.columns:
        cols.append("exchange")
    if "currency" in df.columns:
        cols.append("currency")
    df = df[cols]
    if "exchange" not in df.columns:
        df = df.assign(exchange=None)
    if "currency" not in df.columns:
        df = df.assign(currency=None)
    df["exchange"] = df["exchange"].where(pd.notna(df["exchange"]), None)
    df["currency"] = df["currency"].where(pd.notna(df["currency"]), None)
    records = df.to_dict(orient="records")
    return TypeAdapter(List[Holding]).validate_python(records)