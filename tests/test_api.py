"""HTTP tests for FastAPI routes; DB fixtures live in ``conftest.py`` only."""

from unittest.mock import AsyncMock, patch


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_portfolio_latest_empty(client):
    """Latest portfolio when there are no holdings yet."""
    response = client.get("/portfolio/latest")
    assert response.status_code == 200
    assert response.json()["holdings"] == []


def test_upload_portfolio(client):
    csv_content = b"Ticker,Shares,Average Buy Price,Exchange\nAAPL,10,150.00,TSX\nMSFT,5,300.00,\n"
    response = client.post(
        "/portfolio/upload",
        files={"file": ("test.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert "portfolio_id" in data
    assert data["rows"] == 2


def test_get_latest_portfolio(client, session):
    csv_content = b"Ticker,Shares,Average Buy Price\nGOOG,2,2500.00\n"
    client.post("/portfolio/upload", files={"file": ("test.csv", csv_content, "text/csv")})

    response = client.get("/portfolio/latest")
    assert response.status_code == 200
    data = response.json()
    assert len(data["holdings"]) == 1
    assert data["holdings"][0]["ticker"] == "GOOG"
    assert data["holdings"][0]["shares"] == 2.0


@patch("app.api.routes_recommendations.ensure_signals_async", new_callable=AsyncMock)
def test_recommendations_run(mock_ensure, client, session):
    """Covers routes_recommendations.py logic."""
    from app.models.portfolio import Holding, Portfolio

    assert client.post("/recommendations/run").status_code == 400

    p = Portfolio(name="default")
    session.add(p)
    session.commit()
    h = Holding(portfolio_id=p.id, ticker="NVDA", shares=5, avg_buy_price=400.0)
    session.add(h)
    session.commit()

    res = client.post("/recommendations/run")
    assert res.status_code == 200
    assert "run_id" in res.json()
    assert mock_ensure.called

    res_latest = client.get("/recommendations/latest")
    assert res_latest.status_code == 200
    assert "summary_text" in res_latest.json()
