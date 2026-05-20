"""Root route: ingest tabs, holdings grid, DB actions, recommendations."""

import reflex as rx

from stock_predictor.components.layout import page_header
from stock_predictor.components.portfolio_grid import portfolio_grid
from stock_predictor.components.portfolio_manual_form import manual_entry_form
from stock_predictor.components.portfolio_upload import csv_upload_panel
from stock_predictor.states.portfolio_state import PortfolioState


def dashboard() -> rx.Component:
    """Full vertical layout registered at ``/`` in ``stock_predictor.py``."""
    return rx.vstack(
            page_header(
                "Stock portfolio recommender",
                "Build a tabular portfolio (CSV + manual), sync to SQLite, then run yfinance recommendations.",
            ),
            rx.tabs.root(
                rx.tabs.list(
                    rx.tabs.trigger("Upload CSV", value="csv"),
                    rx.tabs.trigger("Manual entry", value="manual"),
                ),
                rx.tabs.content(csv_upload_panel(), value="csv"),
                rx.tabs.content(manual_entry_form(), value="manual"),
                default_value="csv",
                width="100%",
            ),
            rx.divider(),
            portfolio_grid(),
            rx.hstack(
                rx.button("Load from database", on_click=PortfolioState.load_from_db, variant="soft"),
                rx.button("Clear in-memory table", on_click=PortfolioState.clear_portfolio, color_scheme="orange"),
                rx.button("Sync to database", on_click=PortfolioState.sync_to_database, color_scheme="green"),
                rx.button("Run yfinance + recommendations", on_click=PortfolioState.run_recommendations, color_scheme="blue"),
                spacing="3",
                flex_wrap="wrap",
            ),
            rx.divider(),
            rx.heading("Latest recommendations", size="5"),
            rx.cond(
                PortfolioState.recommendation_summary != "",
                rx.card(
                    rx.vstack(
                        rx.heading("AI Chief Risk Officer Synthesis", size="4"),
                        rx.markdown(PortfolioState.recommendation_summary),
                        spacing="3",
                        width="100%",
                    ),
                    width="100%",
                ),
                rx.text("Run “Sync to database” then “Run yfinance + recommendations” to populate.", color="gray"),
            ),
            rx.table.root(
                rx.table.header(
                    rx.table.row(
                        rx.table.column_header_cell("Ticker"),
                        rx.table.column_header_cell("Action"),
                        rx.table.column_header_cell("Rationale"),
                        rx.table.column_header_cell("AI risk summary"),
                    ),
                ),
                rx.table.body(
                    rx.foreach(
                        PortfolioState.recommendation_items,
                        lambda item: rx.table.row(
                            rx.table.cell(item["ticker"]),
                            rx.table.cell(item["action"]),
                            rx.table.cell(item["rationale"]),
                            rx.table.cell(item["ai_risk_summary"]),
                        ),
                    ),
                ),
                width="100%",
                variant="surface",
            ),
            spacing="5",
            width="100%",
            max_width="1200px",
            padding="6",
        )
