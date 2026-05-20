"""Top-of-page chrome and app shell shared by dashboard routes."""

import reflex as rx

from stock_predictor.components.theme import WS_BORDER, WS_INK, WS_LIME, WS_MUTED, WS_SURFACE, app_shell
from stock_predictor.states.auth_state import AuthState
from stock_predictor.states.portfolio_state import PortfolioState


_NAV_STYLE = {
    "background": WS_SURFACE,
    "border_bottom": f"1px solid {WS_BORDER}",
    "padding": "0.875rem 1.5rem",
    "width": "100%",
    "position": "sticky",
    "top": "0",
    "z_index": "50",
}


def top_nav() -> rx.Component:
    """Sticky header bar with brand mark."""
    return rx.box(
        rx.hstack(
            rx.hstack(
                rx.box(
                    rx.icon("trending-up", size=20, color=WS_INK),
                    style={
                        "background": WS_LIME,
                        "border_radius": "10px",
                        "padding": "0.45rem",
                        "display": "flex",
                        "align_items": "center",
                        "justify_content": "center",
                    },
                ),
                rx.vstack(
                    rx.text("Portfolio", weight="bold", size="4", color=WS_INK),
                    rx.text("Risk-aware recommendations", size="1", color=WS_MUTED),
                    spacing="0",
                    align_items="start",
                ),
                spacing="3",
                align="center",
            ),
            rx.spacer(),
            rx.cond(
                AuthState.is_authenticated,
                rx.hstack(
                    rx.link("History", href="/history", size="2", color=WS_MUTED),
                    rx.text(AuthState.current_username, size="2", color=WS_MUTED),
                    rx.button("Logout", on_click=AuthState.logout, variant="soft", size="2"),
                    spacing="3",
                    align="center",
                ),
                rx.link("Sign in", href="/login", size="2", color=WS_MUTED),
            ),
            rx.cond(
                PortfolioState.loading,
                rx.hstack(
                    rx.spinner(size="2"),
                    rx.text("Updating…", size="2", color=WS_MUTED),
                    spacing="2",
                    align="center",
                ),
                rx.badge("Ready", variant="soft", color_scheme="green", radius="full"),
            ),
            width="100%",
            align="center",
            max_width="1100px",
            margin_x="auto",
        ),
        style=_NAV_STYLE,
    )


def page_container(*children: rx.Component) -> rx.Component:
    """Centered main column."""
    return rx.box(
        *children,
        width="100%",
        max_width="1100px",
        margin_x="auto",
        padding="1.5rem",
        padding_top="1.25rem",
    )


def page_shell(*children: rx.Component) -> rx.Component:
    return app_shell(
        top_nav(),
        page_container(*children),
    )


def auth_page_shell(*children: rx.Component, title: str = "") -> rx.Component:
    """Minimal shell for login/register (no portfolio nav actions)."""
    return app_shell(
        rx.box(
            rx.hstack(
                rx.link(
                    rx.hstack(
                        rx.icon("trending-up", size=20, color=WS_INK),
                        rx.text("Portfolio", weight="bold", size="4", color=WS_INK),
                        spacing="2",
                        align="center",
                    ),
                    href="/",
                ),
                rx.spacer(),
                rx.link("Sign in", href="/login", size="2", color=WS_MUTED),
                width="100%",
                max_width="1100px",
                margin_x="auto",
                padding="1rem 1.5rem",
            ),
            style={
                "background": WS_SURFACE,
                "border_bottom": f"1px solid {WS_BORDER}",
                "width": "100%",
            },
        ),
        page_container(*children),
    )
