"""Root route: ingest tabs, holdings grid, DB actions, recommendations."""

import reflex as rx

from stock_predictor.components.layout import page_shell
from stock_predictor.components.portfolio_grid import portfolio_grid
from stock_predictor.components.portfolio_manual_form import manual_entry_form
from stock_predictor.components.portfolio_upload import csv_upload_panel
from stock_predictor.components.recommendations import recommendations_panel
from stock_predictor.components.theme import (
    WS_BORDER,
    divider,
    ghost_button,
    primary_button,
    secondary_button,
    stat_tile,
)
from stock_predictor.states.portfolio_state import PortfolioState


def _action_bar() -> rx.Component:
    return rx.hstack(
        ghost_button("Load saved", PortfolioState.load_from_db),
        secondary_button("Clear draft", PortfolioState.clear_portfolio),
        secondary_button("Save portfolio", PortfolioState.sync_to_database),
        primary_button("Run analysis", PortfolioState.run_recommendations),
        spacing="3",
        flex_wrap="wrap",
        width="100%",
        justify="end",
    )


def dashboard() -> rx.Component:
    """Wealthsimple-inspired portfolio dashboard."""
    return page_shell(
        rx.vstack(
            rx.hstack(
                stat_tile("Positions", PortfolioState.holdings_count, "In current draft"),
                stat_tile("Signals", PortfolioState.recommendations_count, "From last run"),
                spacing="4",
                width="100%",
                flex_wrap="wrap",
            ),
            _action_bar(),
            divider(),
            rx.tabs.root(
                rx.tabs.list(
                    rx.tabs.trigger(
                        rx.hstack(
                            rx.icon("upload", size=16),
                            rx.text("Import"),
                            spacing="2",
                            align="center",
                        ),
                        value="csv",
                    ),
                    rx.tabs.trigger(
                        rx.hstack(
                            rx.icon("plus", size=16),
                            rx.text("Add position"),
                            spacing="2",
                            align="center",
                        ),
                        value="manual",
                    ),
                    rx.tabs.trigger(
                        rx.hstack(
                            rx.icon("briefcase", size=16),
                            rx.text("Positions"),
                            spacing="2",
                            align="center",
                        ),
                        value="holdings",
                    ),
                    rx.tabs.trigger(
                        rx.hstack(
                            rx.icon("line-chart", size=16),
                            rx.text("Insights"),
                            spacing="2",
                            align="center",
                        ),
                        value="insights",
                    ),
                    style={
                        "background": "#FFFFFF",
                        "border": f"1px solid {WS_BORDER}",
                        "border_radius": "999px",
                        "padding": "0.25rem",
                    },
                ),
                rx.tabs.content(csv_upload_panel(), value="csv", margin_top="1rem"),
                rx.tabs.content(manual_entry_form(), value="manual", margin_top="1rem"),
                rx.tabs.content(portfolio_grid(), value="holdings", margin_top="1rem"),
                rx.tabs.content(recommendations_panel(), value="insights", margin_top="1rem"),
                default_value="holdings",
                width="100%",
            ),
            spacing="5",
            width="100%",
        ),
    )
