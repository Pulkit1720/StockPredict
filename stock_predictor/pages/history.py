"""Groq recommendation history for the logged-in user."""

import reflex as rx

from stock_predictor.components.layout import page_shell
from stock_predictor.components.theme import WS_BORDER, WS_INK, WS_MUTED, WS_SURFACE
from stock_predictor.states.history_state import HistoryState


def _history_row(item: rx.Var) -> rx.Component:
    return rx.accordion.item(
        rx.accordion.trigger(
            rx.hstack(
                rx.text(item["action_type"], weight="bold", color=WS_INK),
                rx.text(item["created_at"], size="2", color=WS_MUTED),
                justify="between",
                width="100%",
            ),
        ),
        rx.accordion.content(
            rx.vstack(
                rx.text("Prompt context (truncated)", weight="bold", size="2"),
                rx.text(item["prompt_context"], size="2", color=WS_MUTED),
                rx.text("Response", weight="bold", size="2"),
                rx.markdown(item["llm_response"]),
                spacing="2",
                align_items="start",
                width="100%",
            ),
        ),
        value=item["accordion_key"],
    )


def _history_accordion() -> rx.Component:
    return rx.cond(
        HistoryState.loading,
        rx.center(rx.spinner(size="3"), padding="3rem"),
        rx.cond(
            HistoryState.history_is_empty,
            rx.text(
                "No Groq recommendation history yet. Run analysis from the dashboard.",
                color=WS_MUTED,
            ),
            rx.accordion.root(
                rx.foreach(HistoryState.history_items, _history_row),
                type="multiple",
                collapsible=True,
                width="100%",
            ),
        ),
    )


def history_page() -> rx.Component:
    return page_shell(
        rx.vstack(
            rx.heading("Recommendation history", size="7", color=WS_INK),
            rx.text("Past Groq CRO narratives tied to your account.", size="2", color=WS_MUTED),
            _history_accordion(),
            spacing="4",
            width="100%",
        ),
    )
