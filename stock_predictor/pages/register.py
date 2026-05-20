"""Registration page."""

import reflex as rx

from stock_predictor.components.layout import auth_page_shell
from stock_predictor.components.theme import WS_BORDER, WS_INK, WS_MUTED, WS_SURFACE
from stock_predictor.states.auth_state import AuthState


def register_page() -> rx.Component:
    return auth_page_shell(
        rx.center(
            rx.card(
                rx.vstack(
                    rx.heading("Create account", size="6", color=WS_INK),
                    rx.text("Start tracking your portfolio", size="2", color=WS_MUTED),
                    rx.form(
                        rx.vstack(
                            rx.input(
                                name="username",
                                placeholder="Username",
                                required=True,
                                width="100%",
                            ),
                            rx.input(
                                name="email",
                                type="email",
                                placeholder="Email",
                                required=True,
                                width="100%",
                            ),
                            rx.input(
                                name="password",
                                type="password",
                                placeholder="Password (min 8 chars)",
                                required=True,
                                width="100%",
                            ),
                            rx.input(
                                name="confirm_password",
                                type="password",
                                placeholder="Confirm password",
                                required=True,
                                width="100%",
                            ),
                            rx.button("Register", type="submit", width="100%"),
                            rx.link("Already have an account?", href="/login", size="2"),
                            spacing="3",
                            width="100%",
                        ),
                        on_submit=AuthState.register,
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
        title="Register",
    )
