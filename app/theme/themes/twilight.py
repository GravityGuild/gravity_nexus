"""Twilight theme — deep purple/indigo backgrounds with lavender and gold accents."""
from __future__ import annotations

from theme.theme_spec import ColorRole, FontRole, ThemeSpec

TWILIGHT_THEME = ThemeSpec(
    name="Twilight",
    palette={
        # Backgrounds
        ColorRole.BG_1: "#06030F",
        ColorRole.BG_2: "#0D0820",
        ColorRole.BG_3: "#120C2D",
        ColorRole.BG_4: "#17103A",
        ColorRole.BG_5: "#221856",
        ColorRole.BG_6: "#2D2072",
        # Text
        ColorRole.TEXT_PRIMARY:   "#EEE8FF",
        ColorRole.TEXT_SECONDARY: "#C0B4E0",
        ColorRole.TEXT_MUTED:     "#9A90C0",
        ColorRole.TEXT_DISABLED:  "rgba(154, 144, 192, 115)",
        # Accents
        ColorRole.ACCENT_PRIMARY:        "#A080FF",
        ColorRole.ACCENT_PRIMARY_DEEP:   "#4A2E9A",
        ColorRole.ACCENT_PRIMARY_TEXT:   "#B898FF",
        ColorRole.ACCENT_SECONDARY:      "#D8B878",
        ColorRole.ACCENT_SECONDARY_TEXT: "#E0C28F",
        ColorRole.ON_ACCENT:             "#06030F",
        # Glow overlays
        ColorRole.ACCENT_PRIMARY_DIM:   "rgba(160, 128, 255, 31)",
        ColorRole.ACCENT_PRIMARY_MED:   "rgba(160, 128, 255, 71)",
        ColorRole.ACCENT_SECONDARY_DIM: "rgba(216, 184, 120, 31)",
        ColorRole.ACCENT_SECONDARY_MED: "rgba(216, 184, 120, 71)",
        # State
        ColorRole.SUCCESS:      "#6EE0A0",
        ColorRole.WARNING:      "#F2A154",
        ColorRole.WARNING_TEXT: "#F7BD8A",
        ColorRole.ERROR:        "#FF6B6B",
        ColorRole.ERROR_TEXT:   "#FFB3B3",
    },
    fonts={
        FontRole.BODY:    "Segoe UI",
        FontRole.DISPLAY: "Orbitron",
        FontRole.MONO:    "Consolas",
    },
)
