"""Wealthsimple-inspired design tokens and reusable UI primitives."""

from __future__ import annotations

from typing import Optional, Union

import reflex as rx

# Palette inspired by Wealthsimple Trade (cream canvas, ink type, lime accent).
WS_BG = "#F7F6F3"
WS_SURFACE = "#FFFFFF"
WS_INK = "#1A1918"
WS_MUTED = "#6F6E6B"
WS_BORDER = "#E6E4DF"
WS_ACCENT = "#1A1918"
WS_LIME = "#D4FF00"
WS_GREEN = "#00875A"
WS_RED = "#C41E3A"
WS_RADIUS = "12px"
WS_SHADOW = "0 1px 2px rgba(26, 25, 24, 0.06), 0 4px 16px rgba(26, 25, 24, 0.04)"

_PAGE_STYLE = {
    "min_height": "100vh",
    "width": "100%",
    "background": WS_BG,
    "color": WS_INK,
    "font_family": "'Inter', 'SF Pro Display', -apple-system, BlinkMacSystemFont, sans-serif",
}

_CARD_STYLE = {
    "background": WS_SURFACE,
    "border": f"1px solid {WS_BORDER}",
    "border_radius": WS_RADIUS,
    "box_shadow": WS_SHADOW,
    "padding": "1.25rem",
    "width": "100%",
}


def app_shell(*children: rx.Component) -> rx.Component:
    """Full-page wrapper with Wealthsimple-style background."""
    return rx.box(*children, style=_PAGE_STYLE)


def section_card(
    *children: rx.Component,
    title: Optional[str] = None,
    subtitle: Optional[str] = None,
) -> rx.Component:
    """White card section."""
    header: list[rx.Component] = []
    if title:
        header.append(
            rx.vstack(
                rx.heading(title, size="5", weight="bold", color=WS_INK),
                rx.cond(
                    bool(subtitle),
                    rx.text(subtitle, size="2", color=WS_MUTED),
                    rx.fragment(),
                ),
                spacing="1",
                align_items="start",
                width="100%",
                margin_bottom="1rem",
            )
        )
    return rx.box(*header, *children, style=_CARD_STYLE)


def section_heading(title: str, subtitle: str = "") -> rx.Component:
    return rx.vstack(
        rx.heading(title, size="6", weight="bold", color=WS_INK),
        rx.cond(
            subtitle != "",
            rx.text(subtitle, size="2", color=WS_MUTED),
            rx.fragment(),
        ),
        spacing="1",
        align_items="start",
        width="100%",
    )


def stat_tile(label: str, value: Union[rx.Var, str, int], hint: str = "") -> rx.Component:
    """Metric tile for portfolio summary row."""
    return rx.box(
        rx.text(
            label,
            size="1",
            color=WS_MUTED,
            style={"text_transform": "uppercase", "letter_spacing": "0.06em"},
        ),
        rx.heading(value, size="7", weight="bold", color=WS_INK),
        rx.cond(
            hint != "",
            rx.text(hint, size="1", color=WS_MUTED),
            rx.fragment(),
        ),
        spacing="1",
        style={
            "background": WS_SURFACE,
            "border": f"1px solid {WS_BORDER}",
            "border_radius": WS_RADIUS,
            "padding": "1rem 1.25rem",
            "flex": "1",
            "min_width": "140px",
        },
    )


def primary_button(label: str, on_click) -> rx.Component:
    return rx.button(
        label,
        on_click=on_click,
        size="3",
        radius="full",
        style={
            "background": WS_ACCENT,
            "color": "#FFFFFF",
            "cursor": "pointer",
            "font_weight": "600",
            "padding_left": "1.25rem",
            "padding_right": "1.25rem",
        },
    )


def secondary_button(label: str, on_click) -> rx.Component:
    return rx.button(
        label,
        on_click=on_click,
        size="3",
        variant="outline",
        radius="full",
        style={
            "border": f"1px solid {WS_BORDER}",
            "color": WS_INK,
            "background": WS_SURFACE,
            "cursor": "pointer",
            "font_weight": "500",
        },
    )


def ghost_button(label: str, on_click) -> rx.Component:
    return rx.button(
        label,
        on_click=on_click,
        size="2",
        variant="ghost",
        radius="full",
        color=WS_MUTED,
    )


def action_badge(action: rx.Var | str) -> rx.Component:
    """Buy / Sell / Hold pill matching trade-app semantics."""
    return rx.match(
        action,
        ("Buy", rx.badge("Buy", color_scheme="green", variant="solid", radius="full", size="2")),
        ("Sell", rx.badge("Sell", color_scheme="red", variant="solid", radius="full", size="2")),
        rx.badge(action, color_scheme="gray", variant="soft", radius="full", size="2"),
    )


def divider() -> rx.Component:
    return rx.box(height="1px", width="100%", style={"background": WS_BORDER})


def list_row(*cells: rx.Component) -> rx.Component:
    """Single holdings / recommendation row."""
    return rx.hstack(
        *cells,
        width="100%",
        align="center",
        padding_y="0.85rem",
        padding_x="0.25rem",
        style={"border_bottom": f"1px solid {WS_BORDER}"},
    )
