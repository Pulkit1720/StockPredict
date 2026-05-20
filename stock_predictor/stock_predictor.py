"""Reflex application entrypoint.

``reflex run`` imports ``app`` from ``stock_predictor.stock_predictor`` (see
``rxconfig.py`` ``app_name``). Pages register routes on ``app``; shared state
lives under ``stock_predictor.states``.
"""

import reflex as rx

from stock_predictor.pages.history import history_page
from stock_predictor.pages.index import dashboard
from stock_predictor.pages.login import login_page
from stock_predictor.pages.register import register_page
from stock_predictor.states.auth_state import AuthState
from stock_predictor.states.history_state import HistoryState

app = rx.App()
app.add_page(dashboard, route="/", title="Portfolio · Insights", on_load=AuthState.require_auth)
app.add_page(login_page, route="/login", title="Sign in", on_load=AuthState.redirect_if_authed)
app.add_page(register_page, route="/register", title="Register", on_load=AuthState.redirect_if_authed)
app.add_page(
    history_page,
    route="/history",
    title="History",
    on_load=[AuthState.require_auth, HistoryState.load_history],
)
