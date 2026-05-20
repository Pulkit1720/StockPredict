"""Reflex application entrypoint.

``reflex run`` imports ``app`` from ``stock_predictor.stock_predictor`` (see
``rxconfig.py`` ``app_name``). Pages register routes on ``app``; shared state
lives under ``stock_predictor.states``.
"""

import reflex as rx

from stock_predictor.pages.index import dashboard

app = rx.App()
app.add_page(dashboard, route="/", title="Portfolio · Insights")
