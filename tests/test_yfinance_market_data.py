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


@pytest.mark.asyncio
async def test_fetch_yfinance_signals_mocked(monkeypatch: pytest.MonkeyPatch):
    class FakeTicker:
        info = {"fiftyTwoWeekHigh": 120.0, "fiftyTwoWeekLow": 80.0, "sector": "Technology", "beta": 1.2}
        news = [
            {"title": "Older story", "providerPublishTime": 1},
            {"title": "Latest story", "providerPublishTime": 3},
        ]

        def history(self, *args, **kwargs):
            return pd.DataFrame({"Close": [95.0, 100.0], "Volume": [100, 1_000_000]})

    async def fake_analyze(ticker: str, headlines: list) -> tuple[str, float]:
        assert ticker == "ZZ"
        assert headlines[0] == "Latest story"
        return ("Mock LLM summary.", 0.25)

    monkeypatch.setattr("app.services.yfinance_market_data.yf.Ticker", lambda *_a, **_k: FakeTicker())
    monkeypatch.setattr("app.services.yfinance_market_data.analyze_ticker_risk", fake_analyze)

    sig = await fetch_yfinance_signals("ZZ", "ZZ")
    assert sig.data_unavailable is False
    assert sig.last_price == 100.0
    assert sig.prev_close == 95.0
    assert sig.volume == 1_000_000
    assert sig.fifty_two_week_high == 120.0
    assert sig.fifty_two_week_low == 80.0
    assert sig.sector == "Technology"
    assert sig.beta == 1.2
    assert sig.news_headline_sample == "Latest story | Older story"
    assert sig.ai_risk_summary == "Mock LLM summary."
    assert sig.ai_sentiment_score == 0.25
