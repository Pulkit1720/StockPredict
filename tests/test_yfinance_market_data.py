from typing import Optional

import pandas as pd
import pytest

from app.services.yfinance_market_data import format_yahoo_ticker, fetch_yfinance_signals


@pytest.mark.parametrize(
    "raw,exchange,expected",
    [
        ("aapl", None, "AAPL"),
        ("scd", "TSXV", "SCD.V"),
        ("shop", "TSX", "SHOP.TO"),
        ("brK.b", None, "BRK.B"),
        ("  x  ", "TORONTO", "X.TO"),
    ],
)
def test_format_yahoo_ticker(raw: str, exchange: Optional[str], expected: str):
    assert format_yahoo_ticker(raw, exchange) == expected


def test_fetch_yfinance_signals_mocked(monkeypatch: pytest.MonkeyPatch):
    class FakeTicker:
        info = {"fiftyTwoWeekHigh": 120.0, "fiftyTwoWeekLow": 80.0}

        def history(self, *args, **kwargs):
            return pd.DataFrame({"Close": [95.0, 100.0], "Volume": [100, 1_000_000]})

    monkeypatch.setattr("app.services.yfinance_market_data.yf.Ticker", lambda *_a, **_k: FakeTicker())
    sig = fetch_yfinance_signals("ZZ", "ZZ")
    assert sig.data_unavailable is False
    assert sig.last_price == 100.0
    assert sig.prev_close == 95.0
    assert sig.volume == 1_000_000
    assert sig.fifty_two_week_high == 120.0
    assert sig.fifty_two_week_low == 80.0
