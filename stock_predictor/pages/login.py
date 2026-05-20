"""Login page."""

import reflex as rx

from stock_predictor.components.layout import auth_page_shell
from stock_predictor.components.theme import WS_BORDER, WS_INK, WS_MUTED, WS_SURFACE
from stock_predictor.states.auth_state import AuthState


def login_page() -> rx.Component:
    return auth_page_shell(
        rx.center(
            rx.card(
                rx.vstack(
                    rx.heading("Sign in", size="6", color=WS_INK),
                    rx.text("Access your portfolio dashboard", size="2", color=WS_MUTED),
                    rx.form(
                        rx.vstack(
                            rx.input(
                                name="username",
                                placeholder="Username",
                                required=True,
                                width="100%",
                            ),
                            rx.input(
                                name="password",
                                type="password",
                                placeholder="Password",
                                required=True,
                                width="100%",
                            ),
                            rx.button("Sign in", type="submit", width="100%"),
                            rx.link("Create an account", href="/register", size="2"),
                            spacing="3",
                            width="100%",
                        ),
                        on_submit=AuthState.login,
                        width="100%",
                    ),
                    spacing="4",
                    width="100%",
                ),
                style={
                    "background": WS_SURFACE,
                    "border": f"1px solid {WS_BORDER}",
                    "padding": "2rem",
                    "width": "100%",
                    "max_width": "28em",
                },
            ),
            min_height="70vh",
            width="100%",
        ),
        title="Sign in",
    )
