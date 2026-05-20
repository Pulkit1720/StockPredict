"""Fetch normalized market fields via yfinance (no ScraperAPI / HTML)."""

from __future__ import annotations

import asyncio
import logging
import math
from typing import List, Optional, Tuple

import pandas as pd
import yfinance as yf

from app.schemas.signals import NormalizedSignals
from app.services.groq_service import analyze_ticker_risk

logger = logging.getLogger(__name__)

SOURCE_ID = "yfinance"

_TSX_ALIASES = frozenset({"TSX", "TORONTO", "TSE", "XTSE"})
_TSXV_ALIASES = frozenset({"TSXV", "TSX-V", "VENTURE", "XTSEV", "TSXV-V"})


def format_yahoo_ticker(raw: str, exchange: Optional[str] = None) -> str:
    """
    Map a portfolio ticker to Yahoo Finance symbol syntax.

    - If the symbol already includes a dot suffix (e.g. ``BRK.B``, ``SCD.V``), it is returned uppercased as-is.
    - If ``exchange`` hints Toronto (TSX), appends ``.TO``.
    - If ``exchange`` hints TSX Venture, appends ``.V`` (e.g. Scandium Canada Ltd as ``SCD`` + TSXV -> ``SCD.V``).
    """
    s = (raw or "").strip().upper()
    if not s:
        return s
    if "." in s:
        return s
    if not exchange:
        return s
    ex = exchange.strip().upper()
    if ex in _TSX_ALIASES:
        return f"{s}.TO"
    if ex in _TSXV_ALIASES:
        return f"{s}.V"
    return s


def _safe_float(value: object) -> Optional[float]:
    if value is None:
        return None
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(x) or math.isinf(x):
        return None
    return x


def _safe_int(value: object) -> Optional[int]:
    f = _safe_float(value)
    if f is None:
        return None
    try:
        return int(f)
    except (TypeError, ValueError, OverflowError):
        return None


def _unavailable(display_ticker: str, reason: str) -> NormalizedSignals:
    logger.warning("yfinance: %s — %s", display_ticker, reason)
    return NormalizedSignals(
        ticker=display_ticker,
        source=SOURCE_ID,
        data_unavailable=True,
        error="Data Unavailable",
    )


def _extract_top_news_headlines(stock: yf.Ticker, limit: int = 3) -> List[str]:
    """Return titles of the ``limit`` most recent news items from ``yf.Ticker.news``."""
    try:
        raw = stock.news
    except Exception as exc:  # noqa: BLE001
        logger.debug("yfinance news unavailable for ticker object: %s", exc)
        return []
    if not isinstance(raw, list) or not raw:
        return []

    def _sort_key(item: object) -> float:
        if not isinstance(item, dict):
            return 0.0
        ts = item.get("providerPublishTime")
        if ts is None:
            ts = item.get("pubDate")
        try:
            return float(ts)
        except (TypeError, ValueError):
            return 0.0

    ordered = sorted(raw, key=_sort_key, reverse=True)
    titles: List[str] = []
    for item in ordered:
        if len(titles) >= limit:
            break
        if not isinstance(item, dict):
            continue
        title = item.get("title")
        if isinstance(title, str) and title.strip():
            titles.append(title.strip())
    return titles


def _sync_fetch_yfinance_signals(display_ticker: str, yahoo_symbol: str) -> Tuple[NormalizedSignals, List[str]]:
    """
    Blocking yfinance fetch: quotes, profile fields, and top news titles.
    AI fields are filled later by :func:`fetch_yfinance_signals`.
    """
    try:
        stock = yf.Ticker(yahoo_symbol)
        headlines = _extract_top_news_headlines(stock, limit=3)

        info: dict = {}
        try:
            info = stock.info or {}
        except Exception as exc:  # noqa: BLE001
            logger.warning("yfinance info() failed for %s: %s", yahoo_symbol, exc)

        hist = pd.DataFrame()
        try:
            hist = stock.history(period="3mo", auto_adjust=False)
        except Exception as exc:  # noqa: BLE001
            logger.warning("yfinance history() failed for %s: %s", yahoo_symbol, exc)

        last_price: Optional[float] = None
        prev_close: Optional[float] = None
        volume: Optional[int] = None

        if hist is not None and not hist.empty and "Close" in hist.columns:
            closes = hist["Close"].dropna()
            if not closes.empty:
                last_price = _safe_float(closes.iloc[-1])
                if len(closes) >= 2:
                    prev_close = _safe_float(closes.iloc[-2])
                if "Volume" in hist.columns:
                    vols = hist["Volume"].dropna()
                    if not vols.empty:
                        volume = _safe_int(vols.iloc[-1])

        if last_price is None:
            last_price = _safe_float(info.get("regularMarketPrice") or info.get("currentPrice"))
        if prev_close is None:
            prev_close = _safe_float(info.get("regularMarketPreviousClose") or info.get("previousClose"))
        if volume is None:
            volume = _safe_int(info.get("regularMarketVolume") or info.get("volume"))

        fifty_high = _safe_float(info.get("fiftyTwoWeekHigh"))
        fifty_low = _safe_float(info.get("fiftyTwoWeekLow"))
        sector = info.get("sector")
        sector_s = sector.strip() if isinstance(sector, str) and sector.strip() else None
        beta = _safe_float(info.get("beta"))
        rec_key = info.get("recommendationKey")
        analyst_consensus = rec_key.strip() if isinstance(rec_key, str) and rec_key.strip() else None

        if last_price is None:
            return _unavailable(display_ticker, "no usable last price (delisted, halted, or empty history)"), headlines

        day_pct: Optional[float] = None
        if prev_close is not None and prev_close != 0:
            day_pct = round((last_price - prev_close) / prev_close * 100.0, 4)

        headline_sample = " | ".join(headlines) if headlines else None

        return (
            NormalizedSignals(
                ticker=display_ticker,
                source=SOURCE_ID,
                last_price=last_price,
                prev_close=prev_close,
                day_change_pct=day_pct,
                volume=volume,
                fifty_two_week_high=fifty_high,
                fifty_two_week_low=fifty_low,
                sector=sector_s,
                beta=beta,
                analyst_consensus=analyst_consensus,
                news_headline_sample=headline_sample,
                data_unavailable=False,
                error=None,
            ),
            headlines,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("yfinance unexpected error for %s (%s)", display_ticker, yahoo_symbol)
        return (
            NormalizedSignals(
                ticker=display_ticker,
                source=SOURCE_ID,
                data_unavailable=True,
                error=f"Data Unavailable ({type(exc).__name__})",
            ),
            [],
        )


async def fetch_yfinance_signals(display_ticker: str, yahoo_symbol: str) -> NormalizedSignals:
    """
    Load last price, previous close, volume, 52-week range, sector/beta, news sample,
    and optional LLM risk/sentiment for ``yahoo_symbol`` (shown as ``display_ticker``).
    """
    base, headlines = await asyncio.to_thread(_sync_fetch_yfinance_signals, display_ticker, yahoo_symbol)
    if base.data_unavailable:
        return base

    summary, score = await analyze_ticker_risk(display_ticker, headlines)
    return base.model_copy(
        update={
            "ai_risk_summary": summary or "",
            "ai_sentiment_score": score,
        }
    )

