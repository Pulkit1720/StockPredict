# Daily Stock Portfolio Recommender

Ingest a portfolio (CSV and/or manual rows), persist to **SQLite** via **SQLModel**, refresh **yfinance** snapshots, and emit **rule-based** Buy/Hold/Sell style notes. The primary UI is **[Reflex](https://reflex.dev/)** (Python + React). An optional **FastAPI** app remains for REST clients, cron, and health checks.

This is a mechanical demo, not investment advice.

## Code layout

| Path | Role |
|------|------|
| `rxconfig.py` | Reflex CLI config (`app_name`, `api_url`, plugins). |
| `stock_predictor/` | Reflex UI: `stock_predictor.py` registers pages; `states/portfolio_state.py` owns DB + recommendation orchestration; `components/` and `pages/` are presentational. |
| `src/app/` | Shared backend: SQLModel models, FastAPI routers, yfinance + recommendation services. Imported by Reflex state with `PYTHONPATH=src` (set by editable install). |
| `tests/` | Parser and domain tests (`pytest`). |
| `scripts/run_daily.sh` | Cron-friendly CLI path (no Reflex). |

**Data flow:** UI builds `portfolio_table` → **Sync to database** replaces `Holding` rows → **Run recommendations** calls `ensure_signals_async` then `build_recommendation_run`, both under `src/app/services/`.

## Requirements

- **Python 3.10+** (required by Reflex)
- Network access for yfinance (Yahoo endpoints)

## CSV format

Required columns: `ticker`, `shares`, `avg_buy_price` (aliases such as `Average Buy Price` are accepted).

Optional columns:

- **`exchange`**: listing hint for Canadian symbols on Yahoo (`TSX` → `.TO`, `TSXV` → `.V`).
- **`currency`**: ISO code such as `USD`, `CAD` (stored on holdings when synced).

If you upgrade from an older SQLite file missing `currency` (or `exchange`) on `holding`, delete `data/app.db` or migrate manually.

## Setup

```bash
cd StockPredictor   # or your repo root
python3.10 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

## Run Reflex UI (recommended)

From the **repository root** (where `rxconfig.py` lives):

```bash
source .venv/bin/activate
reflex run
```

- Frontend defaults to **http://localhost:3000**
- Backend (WebSocket / state) defaults to **http://localhost:8000**
- Set `API_URL` / `REFLEX_API_URL` in `.env` if you expose different hosts (e.g. Docker).

## Optional: FastAPI only

```bash
export PYTHONPATH=src
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Health: `GET http://127.0.0.1:8000/health`

## Daily job (cron)

`scripts/run_daily.sh` sets `TZ=America/New_York` and runs the yfinance + recommendation CLI (no Reflex required).

## Docker

```bash
docker compose up --build
```

Exposes **3000** (frontend) and **8000** (Reflex backend). Mounts a volume for `./data` so SQLite survives restarts.

## Tests

```bash
PYTHONPATH=src pytest
```

## Data disclaimer

yfinance reads Yahoo Finance data; accuracy and availability are not guaranteed. Failed symbols surface as **Data Unavailable** in recommendations without crashing the app.


- **Python 3.10+** (required by Reflex)
- Network access for yfinance (Yahoo endpoints)

## CSV format

Required columns: `ticker`, `shares`, `avg_buy_price` (aliases such as `Average Buy Price` are accepted).

Optional columns:

- **`exchange`**: listing hint for Canadian symbols on Yahoo (`TSX` → `.TO`, `TSXV` → `.V`).
- **`currency`**: ISO code such as `USD`, `CAD` (stored on holdings when synced).

If you upgrade from an older SQLite file missing `currency` (or `exchange`) on `holding`, delete `data/app.db` or migrate manually.

## Setup

```bash
cd StockPredictor   # or your repo root
python3.10 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

## Run Reflex UI (recommended)

From the **repository root** (where `rxconfig.py` lives):

```bash
source .venv/bin/activate
reflex run
```

- Frontend defaults to **http://localhost:3000**
- Backend (WebSocket / state) defaults to **http://localhost:8000**
- Set `API_URL` / `REFLEX_API_URL` in `.env` if you expose different hosts (e.g. Docker).

## Optional: FastAPI only

```bash
export PYTHONPATH=src
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Health: `GET http://127.0.0.1:8000/health`

## Daily job (cron)

`scripts/run_daily.sh` sets `TZ=America/New_York` and runs the yfinance + recommendation CLI (no Reflex required).

## Docker

```bash
docker compose up --build
```

Exposes **3000** (frontend) and **8000** (Reflex backend). Mounts a volume for `./data` so SQLite survives restarts.

## Tests

```bash
PYTHONPATH=src pytest
```

## Data disclaimer

yfinance reads Yahoo Finance data; accuracy and availability are not guaranteed. Failed symbols surface as **Data Unavailable** in recommendations without crashing the app.
