"""Reflex runtime configuration.

This module is loaded by the Reflex CLI (`reflex run`, `reflex export`, etc.).
Environment variables override fields on ``rx.Config`` when prefixed and
uppercased per Reflex docs (e.g. ``API_URL`` for ``api_url``).

Environment
-----------
``REFLEX_API_URL`` / ``API_URL``
    URL the **browser** uses to reach the Reflex **backend** WebSocket/API
    (default backend port is 8000). Set this in Docker or reverse-proxy setups
    so the compiled frontend can reach the correct host.

The FastAPI / SQLModel layer under ``src/app`` uses ``settings.database_url``
(see ``app.config``) for SQLite; that is separate from Reflex's own config.
"""

import os
import sys
from pathlib import Path

# Reflex may use a different venv Python than pytest; ensure ``src/app`` is importable.
_SRC = Path(__file__).resolve().parent / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import reflex as rx
from reflex.plugins import RadixThemesPlugin, SitemapPlugin

_api_url = os.environ.get("REFLEX_API_URL", os.environ.get("API_URL", "http://127.0.0.1:8000"))

config = rx.Config(
    app_name="stock_predictor",
    api_url=_api_url,
    plugins=[
        RadixThemesPlugin(
            theme=rx.theme(
                appearance="light",
                accent_color="grass",
                radius="large",
                scaling="100%",
            )
        ),
        SitemapPlugin(),
    ],
)
