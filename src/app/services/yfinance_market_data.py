"""Fetch normalized market fields via yfinance (no ScraperAPI / HTML)."""

from __future__ import annotations

import logging
import math
from typing import Optional

import pandas as pd
import yfinance as yf

from app.schemas.signals import NormalizedSignals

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


def fetch_yfinance_signals(display_ticker: str, yahoo_symbol: str) -> NormalizedSignals:
    """
    Load last price, previous close, volume, 52-week range for ``yahoo_symbol``;
    persist association under ``display_ticker`` (CSV / portfolio symbol).
    """
    try:
        stock = yf.Ticker(yahoo_symbol)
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

        if last_price is None:
            return _unavailable(display_ticker, "no usable last price (delisted, halted, or empty history)")

        day_pct: Optional[float] = None
        if prev_close is not None and prev_close != 0:
            day_pct = round((last_price - prev_close) / prev_close * 100.0, 4)

        return NormalizedSignals(
            ticker=display_ticker,
            source=SOURCE_ID,
            last_price=last_price,
            prev_close=prev_close,
            day_change_pct=day_pct,
            volume=volume,
            fifty_two_week_high=fifty_high,
            fifty_two_week_low=fifty_low,
            data_unavailable=False,
            error=None,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("yfinance unexpected error for %s (%s)", display_ticker, yahoo_symbol)
        return NormalizedSignals(
            ticker=display_ticker,
            source=SOURCE_ID,
            data_unavailable=True,
            error=f"Data Unavailable ({type(exc).__name__})",
        )

