"""Reflex state for the portfolio dashboard.

``PortfolioState`` is the single source of truth for the UI table. Rows are
plain ``dict`` values so Reflex can serialize state to the client. The flow is:

1. **Ingest** — CSV upload or manual form appends normalized rows to
   ``portfolio_table``.
2. **Persist** — ``sync_to_database`` replaces all ``Holding`` rows for the
   active ``Portfolio`` in SQLite (see ``src/app/models``).
3. **Recommend** — ``run_recommendations`` reads holdings from the DB, refreshes
   yfinance-derived signals via ``ensure_signals_async``, then builds a
   ``RecommendationRun`` and surfaces summary + line items in state.

Always **sync** before **run recommendations** if you only changed the in-memory
table; recommendations always read from the database.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List

import reflex as rx
from reflex.app import UploadFile
from reflex.state import var
from sqlmodel import Session, select

from app.models.db import engine, init_db
from app.models.portfolio import Holding
from app.models.recommendation import RecommendationItem
from app.services.market_data_orchestrator import ensure_signals_async
from app.services.portfolio_access import get_user_portfolio
from app.services.portfolio_ingest import parse_portfolio_csv
from app.services.recommendation import build_recommendation_run
from app.services.ticker_search import search_tickers
from stock_predictor.models.portfolio_columns import CURRENCIES, normalize_row
from stock_predictor.states.auth_state import AuthState


class PortfolioState(rx.State):
    """Tabular portfolio + recommendation results bound to the dashboard.

    Attributes
    ----------
    portfolio_table
        List of row dicts with keys matching ``PORTFOLIO_COLUMNS``.
    loading
        True while any blocking handler runs (shows spinner in header).
    recommendation_summary / recommendation_items
        Latest run output for markdown summary and detail table.
    form_*
        Controlled inputs for the manual-entry tab.
    """

    portfolio_table: List[Dict[str, Any]] = []
    loading: bool = False
    recommendation_summary: str = ""
    recommendation_items: List[Dict[str, str]] = []

    form_ticker: str = ""
    form_shares: str = ""
    form_avg: str = ""
    form_exchange: str = ""
    form_currency: str = "USD"
    ticker_suggestions: List[Dict[str, str]] = []
    ticker_searching: bool = False

    @var(cache=True)
    def show_ticker_suggestions(self) -> bool:
        q = self.form_ticker.strip()
        return len(q) >= 2 and (self.ticker_searching or len(self.ticker_suggestions) > 0)

    async def set_form_ticker(self, value: str):
        self.form_ticker = (value or "").upper()
        q = self.form_ticker.strip()
        if len(q) < 2:
            self.ticker_suggestions = []
            self.ticker_searching = False
            return

        self.ticker_searching = True
        yield

        local: List[Dict[str, str]] = []
        for row in self.portfolio_table:
            sym = str(row.get("ticker", "")).upper()
            if sym and q in sym:
                local.append(
                    {
                        "symbol": sym,
                        "name": "In your portfolio",
                        "exchange": str(row.get("exchange") or ""),
                    }
                )

        try:
            remote = await asyncio.to_thread(search_tickers, q, max_results=8)
        except Exception:  # noqa: BLE001
            remote = []

        merged: List[Dict[str, str]] = []
        seen: set[str] = set()
        for item in [*local, *remote]:
            sym = item.get("symbol", "")
            if not sym or sym in seen:
                continue
            seen.add(sym)
            merged.append(item)
            if len(merged) >= 8:
                break

        self.ticker_suggestions = merged
        self.ticker_searching = False

    def select_ticker_suggestion(self, symbol: str):
        self.form_ticker = (symbol or "").strip().upper()
        self.ticker_suggestions = []
        self.ticker_searching = False

    def set_form_shares(self, value: str):
        self.form_shares = value

    def set_form_avg(self, value: str):
        self.form_avg = value

    def set_form_exchange(self, value: str):
        self.form_exchange = value

    def set_form_currency(self, value: str):
        self.form_currency = value

    @var(cache=True)
    def portfolio_is_empty(self) -> bool:
        """True when there are no in-memory rows (used for empty-state hint)."""
        return len(self.portfolio_table) == 0

    @var(cache=True)
    def holdings_count(self) -> int:
        return len(self.portfolio_table)

    @var(cache=True)
    def recommendations_count(self) -> int:
        return len(self.recommendation_items)

    async def _require_user_id(self) -> int | None:
        auth = await self.get_state(AuthState)
        uid = auth.current_user_id
        return int(uid) if uid else None

    async def load_from_db(self):
        """Replace ``portfolio_table`` with holdings from the active portfolio."""
        self.loading = True
        yield
        try:
            user_id = await self._require_user_id()
            if not user_id:
                yield rx.toast.error("Please sign in to load your portfolio")
                return
            init_db()
            with Session(engine) as session:
                p = get_user_portfolio(session, user_id)
                hs = session.exec(select(Holding).where(Holding.portfolio_id == p.id)).all()
                self.portfolio_table = [
                    {
                        "ticker": h.ticker,
                        "shares": float(h.shares),
                        "avg_buy_price": float(h.avg_buy_price),
                        "exchange": h.exchange,
                        "currency": h.currency or "USD",
                    }
                    for h in hs
                ]
            yield rx.toast.info("Holdings loaded from database")
        except Exception as exc:  # noqa: BLE001
            yield rx.toast.error(f"Load failed: {exc}")
        finally:
            self.loading = False

    def add_manual_row(self):
        """Append one row from form fields; clears form on success."""
        self.loading = True
        yield
        try:
            row = normalize_row(
                {
                    "ticker": self.form_ticker,
                    "shares": float(self.form_shares),
                    "avg_buy_price": float(self.form_avg),
                    "exchange": self.form_exchange or None,
                    "currency": self.form_currency or "USD",
                }
            )
            self.portfolio_table = [*self.portfolio_table, row]
            self.form_ticker = ""
            self.form_shares = ""
            self.form_avg = ""
            self.form_exchange = ""
            self.form_currency = "USD"
            self.ticker_suggestions = []
            self.ticker_searching = False
            yield rx.toast.success("Row added to portfolio")
        except Exception as exc:  # noqa: BLE001
            yield rx.toast.error(str(exc))
        finally:
            self.loading = False

    def clear_portfolio(self):
        """Drop all in-memory rows without touching the database."""
        self.portfolio_table = []
        return rx.toast.warning("Cleared in-memory portfolio (not saved to DB yet)")

    async def handle_csv_upload(self, files: List[UploadFile]):
        """Parse the first uploaded CSV and append normalized rows."""
        self.loading = True
        yield
        try:
            if not files:
                yield rx.toast.warning("No file selected")
                return
            raw = await files[0].read()
            holdings = parse_portfolio_csv(raw)
            new_rows: List[Dict[str, Any]] = []
            for h in holdings:
                new_rows.append(
                    normalize_row(
                        {
                            "ticker": h.ticker,
                            "shares": h.shares,
                            "avg_buy_price": h.avg_buy_price,
                            "exchange": h.exchange,
                            "currency": getattr(h, "currency", None) or "USD",
                        }
                    )
                )
            self.portfolio_table = [*self.portfolio_table, *new_rows]
            yield rx.toast.success(f"Added {len(new_rows)} row(s) from CSV")
        except Exception as exc:  # noqa: BLE001
            yield rx.toast.error(str(exc))
        finally:
            self.loading = False

    async def sync_to_database(self):
        """Replace DB holdings for the user's portfolio with ``portfolio_table``."""
        self.loading = True
        yield
        try:
            user_id = await self._require_user_id()
            if not user_id:
                yield rx.toast.error("Please sign in to save your portfolio")
                return
            rows = list(self.portfolio_table)
            if not rows:
                yield rx.toast.warning("Nothing to sync")
                return
            init_db()
            with Session(engine) as session:
                p = get_user_portfolio(session, user_id)
                for h in session.exec(select(Holding).where(Holding.portfolio_id == p.id)).all():
                    session.delete(h)
                session.commit()
                for r in rows:
                    session.add(
                        Holding(
                            portfolio_id=p.id,
                            ticker=r["ticker"],
                            shares=float(r["shares"]),
                            avg_buy_price=float(r["avg_buy_price"]),
                            exchange=r.get("exchange"),
                            currency=r.get("currency") or "USD",
                        )
                    )
                session.commit()
            yield rx.toast.success("Portfolio saved to database")
        except Exception as exc:  # noqa: BLE001
            yield rx.toast.error(str(exc))
        finally:
            self.loading = False

    async def run_recommendations(self):
        """Fetch signals, persist a recommendation run, and refresh UI state."""
        self.loading = True
        yield
        try:
            user_id = await self._require_user_id()
            if not user_id:
                yield rx.toast.error("Please sign in to run analysis")
                return
            init_db()
            with Session(engine) as session:
                p = get_user_portfolio(session, user_id)
                holdings = session.exec(select(Holding).where(Holding.portfolio_id == p.id)).all()
                if not holdings:
                    yield rx.toast.error("No holdings in database — sync portfolio first")
                    return
                ticker_rows = [(h.ticker, h.exchange) for h in holdings]
                await ensure_signals_async(session, ticker_rows)
                run = await build_recommendation_run(session, p.id, user_id=user_id)
                items = session.exec(
                    select(RecommendationItem).where(RecommendationItem.run_id == run.id)
                ).all()
                self.recommendation_summary = str(run.summary_text or "")
                self.recommendation_items = [
                    {
                        "ticker": i.ticker,
                        "action": i.action,
                        "rationale": i.rationale,
                        "ai_risk_summary": i.ai_risk_summary or "",
                    }
                    for i in items
                ]
            yield rx.toast.success("Recommendations updated")
        except Exception as exc:  # noqa: BLE001
            yield rx.toast.error(str(exc))
        finally:
            self.loading = False

    @staticmethod
    def currency_options() -> List[str]:
        """ISO codes for ``rx.select`` bindings (mirrors ``CURRENCIES``)."""
        return CURRENCIES
