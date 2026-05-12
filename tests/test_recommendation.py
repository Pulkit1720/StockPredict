from pydantic import ValidationError
import pytest

from app.schemas.signals import NormalizedSignals
from app.services.recommendation import _score_from_signals


def test_score_sell_on_large_drop():
    sig = NormalizedSignals(
        ticker="X",
        source="t",
        last_price=90,
        prev_close=100,
        day_change_pct=-10.0,
    )
    action, rationale = _score_from_signals(sig, avg_buy=100)
    assert action == "Sell"
    assert "downside" in rationale.lower() or "daily move" in rationale.lower()


def test_score_buy_on_momentum():
    sig = NormalizedSignals(ticker="X", source="t", last_price=110, prev_close=100, day_change_pct=5.0)
    action, _ = _score_from_signals(sig, avg_buy=100)
    assert action == "Buy"


def test_score_hold_neutral():
    sig = NormalizedSignals(ticker="X", source="t", last_price=101, prev_close=100, day_change_pct=1.0)
    action, _ = _score_from_signals(sig, avg_buy=100)
    assert action == "Hold"


def test_score_error_defaults_hold():
    sig = NormalizedSignals(ticker="X", source="t", error="boom", data_unavailable=False)
    action, rationale = _score_from_signals(sig, avg_buy=10)
    assert action == "Hold"
    assert "boom" in rationale


def test_score_data_unavailable():
    sig = NormalizedSignals(ticker="X", source="yfinance", data_unavailable=True, error="Data Unavailable")
    action, rationale = _score_from_signals(sig, avg_buy=10)
    assert action == "Hold"
    assert "data unavailable" in rationale.lower()
