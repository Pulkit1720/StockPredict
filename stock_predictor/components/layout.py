"""Top-of-page chrome shared by dashboard routes."""

import reflex as rx

from stock_predictor.states.portfolio_state import PortfolioState


def page_header(title: str, subtitle: str) -> rx.Component:
    """Heading stack with optional spinner when ``PortfolioState.loading`` is true."""
    return rx.vstack(
        rx.heading(title, size="8"),
        rx.text(subtitle, color="gray"),
        rx.cond(PortfolioState.loading, rx.hstack(rx.spinner(), rx.text("Working…")), rx.fragment()),
        spacing="2",
        width="100%",
        align_items="start",
    )
