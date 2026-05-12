"""Shared column names and normalization for portfolio rows.

The Reflex UI and CSV ingest both converge on the same logical columns so rows
can be appended from uploads, manual forms, or the database interchangeably.

Constants
---------
PORTFOLIO_COLUMNS
    Stable column order for tables and persistence.
CURRENCIES
    ISO codes offered in the manual-entry currency selector (extend as needed).
"""

from typing import Any, Dict, List

PORTFOLIO_COLUMNS: List[str] = ["ticker", "shares", "avg_buy_price", "exchange", "currency"]

CURRENCIES: List[str] = ["USD", "CAD", "EUR", "GBP"]


def normalize_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Return a plain dict with ``PORTFOLIO_COLUMNS`` keys and normalized values.

    - ``ticker`` is uppercased and stripped.
    - Blank ``exchange`` becomes ``None``; otherwise uppercased.
    - ``currency`` defaults to ``USD`` when missing or blank.
    """
    ex = row.get("exchange")
    if ex is not None and isinstance(ex, str) and not ex.strip():
        ex = None
    elif isinstance(ex, str):
        ex = ex.strip().upper()
    cur = row.get("currency") or "USD"
    if isinstance(cur, str):
        cur = cur.strip().upper() or "USD"
    return {
        "ticker": str(row["ticker"]).strip().upper(),
        "shares": float(row["shares"]),
        "avg_buy_price": float(row["avg_buy_price"]),
        "exchange": ex,
        "currency": cur,
    }
