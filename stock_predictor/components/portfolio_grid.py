"""Read-only table of the in-memory ``portfolio_table``."""

import reflex as rx

from stock_predictor.models.portfolio_columns import PORTFOLIO_COLUMNS
from stock_predictor.states.portfolio_state import PortfolioState


def portfolio_grid() -> rx.Component:
    """``rx.foreach`` over rows; shows a hint when ``portfolio_is_empty``."""
    return rx.vstack(
        rx.heading("Combined holdings", size="5"),
        rx.table.root(
            rx.table.header(
                rx.table.row(
                    *[
                        rx.table.column_header_cell(col.replace("_", " ").title())
                        for col in PORTFOLIO_COLUMNS
                    ],
                ),
            ),
            rx.table.body(
                rx.foreach(
                    PortfolioState.portfolio_table,
                    lambda row: rx.table.row(
                        rx.table.cell(row["ticker"]),
                        rx.table.cell(row["shares"]),
                        rx.table.cell(row["avg_buy_price"]),
                        rx.table.cell(row["exchange"]),
                        rx.table.cell(row["currency"]),
                    ),
                ),
            ),
            width="100%",
            variant="surface",
        ),
        rx.cond(
            PortfolioState.portfolio_is_empty,
            rx.text("No rows yet — upload CSV, add manually, or load from database.", color="gray"),
            rx.fragment(),
        ),
        spacing="3",
        width="100%",
    )
