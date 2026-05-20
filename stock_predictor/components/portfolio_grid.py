"""Holdings list styled like a brokerage positions table."""

import reflex as rx

from stock_predictor.components.theme import WS_INK, WS_MUTED, list_row, section_card
from stock_predictor.states.portfolio_state import PortfolioState


def _holding_row(row: dict) -> rx.Component:
    return list_row(
        rx.vstack(
            rx.text(row["ticker"], weight="bold", size="3", color=WS_INK),
            rx.hstack(
                rx.text(row["shares"], size="2", color=WS_MUTED),
                rx.text(" shares", size="2", color=WS_MUTED),
                spacing="0",
            ),
            spacing="0",
            align_items="start",
        ),
        rx.spacer(),
        rx.vstack(
            rx.text("Avg cost", size="1", color=WS_MUTED),
            rx.text(row["avg_buy_price"], size="3", weight="medium", color=WS_INK),
            spacing="0",
            align_items="end",
        ),
        rx.vstack(
            rx.text("Exchange", size="1", color=WS_MUTED),
            rx.cond(
                row["exchange"] != "",
                rx.text(row["exchange"], size="2", color=WS_INK),
                rx.text("—", size="2", color=WS_MUTED),
            ),
            spacing="0",
            align_items="end",
            min_width="4rem",
        ),
        rx.badge(row["currency"], variant="soft", color_scheme="gray", radius="full", size="1"),
    )


def portfolio_grid() -> rx.Component:
    """Positions list with empty state."""
    return section_card(
        rx.hstack(
            rx.text("Positions", weight="bold", size="4", color=WS_INK),
            rx.spacer(),
            rx.text(
                PortfolioState.holdings_count,
                " holdings",
                size="2",
                color=WS_MUTED,
            ),
            width="100%",
            align="center",
            margin_bottom="0.5rem",
        ),
        rx.cond(
            PortfolioState.portfolio_is_empty,
            rx.center(
                rx.vstack(
                    rx.icon("briefcase", size=36, color=WS_MUTED),
                    rx.text("No positions yet", weight="medium", color=WS_INK),
                    rx.text(
                        "Import a CSV or add a holding to build your portfolio.",
                        size="2",
                        color=WS_MUTED,
                        text_align="center",
                    ),
                    spacing="2",
                    align="center",
                    padding_y="2rem",
                ),
                width="100%",
            ),
            rx.vstack(
                rx.hstack(
                    rx.text("Symbol", size="1", color=WS_MUTED, flex="2"),
                    rx.spacer(),
                    rx.text("Avg cost", size="1", color=WS_MUTED, min_width="5rem", text_align="right"),
                    rx.text("Listing", size="1", color=WS_MUTED, min_width="4rem", text_align="right"),
                    rx.box(width="3rem"),
                    width="100%",
                    padding_x="0.25rem",
                    padding_bottom="0.5rem",
                ),
                rx.foreach(PortfolioState.portfolio_table, _holding_row),
                spacing="0",
                width="100%",
            ),
        ),
        title="",
    )
