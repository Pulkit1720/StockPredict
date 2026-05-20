"""Yahoo Finance symbol search for ticker autocomplete."""

from __future__ import annotations

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)

# Offline fallback when Yahoo search is unavailable.
_POPULAR_SYMBOLS: tuple[tuple[str, str, str], ...] = (
    ("AAPL", "Apple Inc.", "NASDAQ"),
    ("MSFT", "Microsoft Corporation", "NASDAQ"),
    ("GOOGL", "Alphabet Inc.", "NASDAQ"),
    ("AMZN", "Amazon.com, Inc.", "NASDAQ"),
    ("NVDA", "NVIDIA Corporation", "NASDAQ"),
    ("META", "Meta Platforms, Inc.", "NASDAQ"),
    ("TSLA", "Tesla, Inc.", "NASDAQ"),
    ("BRK.B", "Berkshire Hathaway Inc.", "NYSE"),
    ("JPM", "JPMorgan Chase & Co.", "NYSE"),
    ("V", "Visa Inc.", "NYSE"),
    ("SHOP", "Shopify Inc.", "NASDAQ"),
    ("SHOP.TO", "Shopify Inc.", "TSX"),
    ("RY.TO", "Royal Bank of Canada", "TSX"),
    ("TD.TO", "Toronto-Dominion Bank", "TSX"),
    ("ENB.TO", "Enbridge Inc.", "TSX"),
    ("SCD.V", "Scandium Canada Ltd.", "TSXV"),
)


def _fallback_search(query: str, *, max_results: int) -> List[Dict[str, str]]:
    q = query.strip().upper()
    if not q:
        return []
    matches: List[Dict[str, str]] = []
    for symbol, name, exchange in _POPULAR_SYMBOLS:
        if q in symbol or q in name.upper():
            matches.append({"symbol": symbol, "name": name, "exchange": exchange})
        if len(matches) >= max_results:
            break
    return matches


def search_tickers(query: str, *, max_results: int = 8) -> List[Dict[str, str]]:
    """
  Return up to ``max_results`` suggestions as ``{symbol, name, exchange}`` dicts.

  Uses ``yfinance.Search`` when available; falls back to a small static list.
  """
    q = (query or "").strip()
    if len(q) < 1:
        return []

    try:
        import yfinance as yf

        search = yf.Search(q, max_results=max_results)
        quotes = search.quotes or []
        out: List[Dict[str, str]] = []
        seen: set[str] = set()
        for item in quotes:
            if not isinstance(item, dict):
                continue
            symbol = item.get("symbol")
            if not symbol:
                continue
            sym = str(symbol).upper()
            if sym in seen:
                continue
            seen.add(sym)
            name = str(item.get("longname") or item.get("shortname") or "").strip()
            exchange = str(item.get("exchDisp") or item.get("exchange") or "").strip()
            out.append({"symbol": sym, "name": name, "exchange": exchange})
            if len(out) >= max_results:
                break
        if out:
            return out
    except Exception as exc:  # noqa: BLE001
        logger.warning("ticker search failed for %r: %s", q, exc)

    return _fallback_search(q, max_results=max_results)
