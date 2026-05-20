"""Single-file CSV upload using Reflex ``rx.upload``."""

import reflex as rx

from stock_predictor.components.theme import WS_BORDER, WS_MUTED, WS_SURFACE, section_card
from stock_predictor.states.portfolio_state import PortfolioState


def csv_upload_panel() -> rx.Component:
    """Dropzone that forwards the first file to ``PortfolioState.handle_csv_upload``."""
    return section_card(
        rx.upload.root(
            rx.vstack(
                rx.box(
                    rx.icon("upload", size=28),
                    style={
                        "background": WS_SURFACE,
                        "border": f"1px solid {WS_BORDER}",
                        "border_radius": "999px",
                        "padding": "0.75rem",
                    },
                ),
                rx.text("Import portfolio CSV", weight="bold", size="3"),
                rx.text("Drag and drop or click to browse", size="2", color=WS_MUTED),
                rx.text(
                    "Required: ticker, shares, avg_buy_price · Optional: exchange, currency",
                    size="1",
                    color=WS_MUTED,
                    text_align="center",
                ),
                align="center",
                spacing="3",
                padding="2.5rem 1rem",
            ),
            id="portfolio_csv",
            accept={"text/csv": [".csv"]},
            max_files=1,
            on_drop=PortfolioState.handle_csv_upload,
            width="100%",
            style={
                "border": f"2px dashed {WS_BORDER}",
                "border_radius": "12px",
                "background": "#FAFAF8",
                "cursor": "pointer",
            },
        ),
        title="Import from file",
        subtitle="Bulk-add positions from a spreadsheet export.",
    )
