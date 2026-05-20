"""AI risk synthesis and recommendation positions list."""

import reflex as rx

from stock_predictor.components.theme import WS_INK, WS_MUTED, action_badge, list_row, section_card
from stock_predictor.states.portfolio_state import PortfolioState


def _recommendation_row(item: dict) -> rx.Component:
    return list_row(
        rx.vstack(
            rx.text(item["ticker"], weight="bold", size="3", color=WS_INK),
            action_badge(item["action"]),
            spacing="2",
            align_items="start",
        ),
        rx.spacer(),
        rx.vstack(
            rx.text("Rationale", size="1", color=WS_MUTED),
            rx.text(item["rationale"], size="2", color=WS_INK, line_height="1.5"),
            spacing="1",
            align_items="start",
            max_width="42%",
        ),
        rx.vstack(
            rx.text("AI risk", size="1", color=WS_MUTED),
            rx.cond(
                item["ai_risk_summary"] != "",
                rx.text(item["ai_risk_summary"], size="2", color=WS_INK, line_height="1.5"),
                rx.text("—", size="2", color=WS_MUTED),
            ),
            spacing="1",
            align_items="start",
            max_width="38%",
        ),
    )


def recommendations_panel() -> rx.Component:
    return rx.vstack(
        section_card(
            rx.cond(
                PortfolioState.recommendation_summary != "",
                rx.box(
                    rx.markdown.root(PortfolioState.recommendation_summary),
                    width="100%",
                    style={"line_height": "1.7", "color": WS_INK},
                ),
                rx.center(
                    rx.vstack(
                        rx.icon("sparkles", size=32, color=WS_MUTED),
                        rx.text("Insights not generated yet", weight="medium", color=WS_INK),
                        rx.text(
                            "Sync your portfolio, then run analysis to see the CRO synthesis.",
                            size="2",
                            color=WS_MUTED,
                            text_align="center",
                        ),
                        spacing="2",
                        padding_y="1.5rem",
                    ),
                    width="100%",
                ),
            ),
            title="Chief Risk Officer",
            subtitle="Portfolio-level systemic risk and hedging guidance",
        ),
        section_card(
            rx.hstack(
                rx.text("Signals", weight="bold", size="4", color=WS_INK),
                rx.spacer(),
                rx.text(
                    PortfolioState.recommendations_count,
                    " tickers",
                    size="2",
                    color=WS_MUTED,
                ),
                width="100%",
                margin_bottom="0.5rem",
            ),
            rx.cond(
                PortfolioState.recommendations_count > 0,
                rx.vstack(
                    rx.foreach(PortfolioState.recommendation_items, _recommendation_row),
                    spacing="0",
                    width="100%",
                ),
                rx.text(
                    "No recommendations yet. Run analysis after syncing positions.",
                    size="2",
                    color=WS_MUTED,
                ),
            ),
            title="Today's actions",
            subtitle="Rule-based signals enriched with headline risk",
        ),
        spacing="4",
        width="100%",
    )
