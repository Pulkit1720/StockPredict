"""Single-file CSV upload using Reflex ``rx.upload``."""

import reflex as rx

from stock_predictor.states.portfolio_state import PortfolioState


def csv_upload_panel() -> rx.Component:
    """Dropzone that forwards the first file to ``PortfolioState.handle_csv_upload``."""
    return rx.vstack(
        rx.text("Drag and drop a CSV here, or click to browse.", weight="medium"),
        rx.text("Required columns: ticker, shares, avg_buy_price. Optional: exchange, currency.", size="1", color="gray"),
        rx.upload.root(
            rx.vstack(
                rx.icon("upload", size=48, color="gray"),
                rx.text("CSV upload", size="2"),
                align="center",
                padding="6",
            ),
            id="portfolio_csv",
            accept={"text/csv": [".csv"]},
            max_files=1,
            on_drop=PortfolioState.handle_csv_upload,
            border="2px dashed",
            border_color="gray",
            border_radius="md",
            padding="2",
            width="100%",
        ),
        spacing="3",
        width="100%",
    )
