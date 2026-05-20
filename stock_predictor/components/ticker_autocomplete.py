"""Ticker input with Yahoo Finance search suggestions."""

import reflex as rx

from stock_predictor.components.theme import WS_BORDER, WS_INK, WS_MUTED, WS_SURFACE
from stock_predictor.states.portfolio_state import PortfolioState


def _suggestion_row(item: dict) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.text(item["symbol"], weight="bold", size="2", color=WS_INK),
            rx.text(item["name"], size="2", color=WS_MUTED, overflow="hidden", text_overflow="ellipsis"),
            rx.spacer(),
            rx.cond(
                item["exchange"] != "",
                rx.text(item["exchange"], size="1", color=WS_MUTED),
                rx.fragment(),
            ),
            width="100%",
            align="center",
            spacing="2",
        ),
        width="100%",
        padding="0.65rem 0.85rem",
        cursor="pointer",
        on_click=PortfolioState.select_ticker_suggestion(item["symbol"]),
        style={"_hover": {"background": "#F3F2EF"}},
    )


def ticker_autocomplete_input() -> rx.Component:
    """Controlled ticker field with dropdown suggestions."""
    return rx.box(
        rx.input(
            placeholder="Search symbol (e.g. AAPL, SHOP.TO)",
            value=PortfolioState.form_ticker,
            on_change=PortfolioState.set_form_ticker,
            size="3",
            radius="large",
            width="100%",
            auto_complete=False,
        ),
        rx.cond(
            PortfolioState.show_ticker_suggestions,
            rx.box(
                rx.cond(
                    PortfolioState.ticker_searching,
                    rx.hstack(
                        rx.spinner(size="1"),
                        rx.text("Searching symbols…", size="2", color=WS_MUTED),
                        spacing="2",
                        padding="0.65rem 0.85rem",
                    ),
                    rx.foreach(PortfolioState.ticker_suggestions, _suggestion_row),
                ),
                position="absolute",
                top="100%",
                left="0",
                right="0",
                margin_top="0.35rem",
                z_index="20",
                style={
                    "background": WS_SURFACE,
                    "border": f"1px solid {WS_BORDER}",
                    "border_radius": "10px",
                    "box_shadow": "0 8px 24px rgba(26, 25, 24, 0.12)",
                    "max_height": "240px",
                    "overflow_y": "auto",
                },
            ),
            rx.fragment(),
        ),
        position="relative",
        width="100%",
    )
