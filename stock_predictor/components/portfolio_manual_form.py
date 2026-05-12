"""Controlled inputs for one holding row (same fields as CSV ingest)."""

import reflex as rx

from stock_predictor.models.portfolio_columns import CURRENCIES
from stock_predictor.states.portfolio_state import PortfolioState


def manual_entry_form() -> rx.Component:
    """Form bound to ``PortfolioState`` form fields and ``add_manual_row``."""
    return rx.vstack(
        rx.hstack(
            rx.vstack(
                rx.text("Ticker", size="1", weight="bold"),
                rx.input(
                    placeholder="e.g. AAPL",
                    value=PortfolioState.form_ticker,
                    on_change=PortfolioState.set_form_ticker,
                    width="100%",
                ),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Shares", size="1", weight="bold"),
                rx.input(
                    placeholder="10",
                    value=PortfolioState.form_shares,
                    on_change=PortfolioState.set_form_shares,
                    width="100%",
                ),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Avg buy price", size="1", weight="bold"),
                rx.input(
                    placeholder="150.25",
                    value=PortfolioState.form_avg,
                    on_change=PortfolioState.set_form_avg,
                    width="100%",
                ),
                spacing="1",
            ),
            spacing="4",
            width="100%",
            flex_wrap="wrap",
        ),
        rx.hstack(
            rx.vstack(
                rx.text("Exchange (optional)", size="1", weight="bold"),
                rx.input(
                    placeholder="TSX, TSXV, …",
                    value=PortfolioState.form_exchange,
                    on_change=PortfolioState.set_form_exchange,
                    width="100%",
                ),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Currency", size="1", weight="bold"),
                rx.select(
                    CURRENCIES,
                    placeholder="Currency",
                    value=PortfolioState.form_currency,
                    on_change=PortfolioState.set_form_currency,
                    width="180px",
                ),
                spacing="1",
            ),
            spacing="4",
            width="100%",
            flex_wrap="wrap",
        ),
        rx.button("Add row to portfolio", on_click=PortfolioState.add_manual_row, color_scheme="blue"),
        spacing="4",
        width="100%",
    )
