"""Controlled inputs for one holding row (same fields as CSV ingest)."""

import reflex as rx

from stock_predictor.components.theme import WS_MUTED, primary_button, section_card
from stock_predictor.components.ticker_autocomplete import ticker_autocomplete_input
from stock_predictor.models.portfolio_columns import CURRENCIES
from stock_predictor.states.portfolio_state import PortfolioState


def _field(label: str, child: rx.Component) -> rx.Component:
    return rx.vstack(
        rx.text(label, size="1", weight="medium", color=WS_MUTED),
        child,
        spacing="1",
        flex="1",
        min_width="140px",
    )


def manual_entry_form() -> rx.Component:
    """Form bound to ``PortfolioState`` form fields and ``add_manual_row``."""
    return section_card(
        rx.vstack(
            rx.hstack(
                _field("Ticker", ticker_autocomplete_input()),
                _field(
                    "Shares",
                    rx.input(
                        placeholder="10",
                        value=PortfolioState.form_shares,
                        on_change=PortfolioState.set_form_shares,
                        size="3",
                        radius="large",
                        width="100%",
                    ),
                ),
                _field(
                    "Avg buy price",
                    rx.input(
                        placeholder="150.25",
                        value=PortfolioState.form_avg,
                        on_change=PortfolioState.set_form_avg,
                        size="3",
                        radius="large",
                        width="100%",
                    ),
                ),
                spacing="4",
                width="100%",
                flex_wrap="wrap",
            ),
            rx.hstack(
                _field(
                    "Exchange (optional)",
                    rx.input(
                        placeholder="TSX, TSXV",
                        value=PortfolioState.form_exchange,
                        on_change=PortfolioState.set_form_exchange,
                        size="3",
                        radius="large",
                        width="100%",
                    ),
                ),
                _field(
                    "Currency",
                    rx.select(
                        CURRENCIES,
                        placeholder="USD",
                        value=PortfolioState.form_currency,
                        on_change=PortfolioState.set_form_currency,
                        size="3",
                        width="100%",
                    ),
                ),
                spacing="4",
                width="100%",
                flex_wrap="wrap",
            ),
            rx.hstack(
                primary_button("Add position", PortfolioState.add_manual_row),
                justify="start",
                width="100%",
                padding_top="0.5rem",
            ),
            spacing="4",
            width="100%",
        ),
        title="Add a position",
        subtitle="Enter one holding at a time — same fields as your CSV.",
    )
