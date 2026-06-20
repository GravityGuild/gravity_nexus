"""Verdant theme — dark forest green backgrounds with emerald and amber accents."""
from __future__ import annotations

from theme.theme_spec import ColorRole, FontRole, ThemeSpec

VERDANT_THEME = ThemeSpec(
    name="Verdant",
    palette={
        # Backgrounds
        ColorRole.BG_1: "#030F05",
        ColorRole.BG_2: "#071808",
        ColorRole.BG_3: "#09200C",
        ColorRole.BG_4: "#0C2810",
        ColorRole.BG_5: "#123818",
        ColorRole.BG_6: "#184820",
        # Text
        ColorRole.TEXT_PRIMARY:   "#EEF8EE",
        ColorRole.TEXT_SECONDARY: "#B4D4B8",
        ColorRole.TEXT_MUTED:     "#8AAE8E",
        ColorRole.TEXT_DISABLED:  "rgba(138, 174, 142, 115)",
        # Accents
        ColorRole.ACCENT_PRIMARY:        "#4DDB80",
        ColorRole.ACCENT_PRIMARY_DEEP:   "#1A6B38",
        ColorRole.ACCENT_PRIMARY_TEXT:   "#6AE695",
        ColorRole.ACCENT_SECONDARY:      "#D4A040",
        ColorRole.ACCENT_SECONDARY_TEXT: "#DDB858",
        ColorRole.ON_ACCENT:             "#030F05",
        # Glow overlays
        ColorRole.ACCENT_PRIMARY_DIM:   "rgba(77, 219, 128, 31)",
        ColorRole.ACCENT_PRIMARY_MED:   "rgba(77, 219, 128, 71)",
        ColorRole.ACCENT_SECONDARY_DIM: "rgba(212, 160, 64, 31)",
        ColorRole.ACCENT_SECONDARY_MED: "rgba(212, 160, 64, 71)",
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
