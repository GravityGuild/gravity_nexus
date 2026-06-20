"""Crimson theme — deep red backgrounds with coral and gold accents."""
from __future__ import annotations

from theme.theme_spec import ColorRole, FontRole, ThemeSpec

CRIMSON_THEME = ThemeSpec(
    name="Crimson",
    palette={
        # Backgrounds
        ColorRole.BG_1: "#0C0203",
        ColorRole.BG_2: "#170507",
        ColorRole.BG_3: "#1F0709",
        ColorRole.BG_4: "#270A0C",
        ColorRole.BG_5: "#341114",
        ColorRole.BG_6: "#41181C",
        # Text
        ColorRole.TEXT_PRIMARY:   "#F8EEF0",
        ColorRole.TEXT_SECONDARY: "#D4B8BD",
        ColorRole.TEXT_MUTED:     "#B09098",
        ColorRole.TEXT_DISABLED:  "rgba(176, 144, 152, 115)",
        # Accents
        ColorRole.ACCENT_PRIMARY:        "#FF5470",
        ColorRole.ACCENT_PRIMARY_DEEP:   "#8A1F2E",
        ColorRole.ACCENT_PRIMARY_TEXT:   "#FF7A8F",
        ColorRole.ACCENT_SECONDARY:      "#D4A55A",
        ColorRole.ACCENT_SECONDARY_TEXT: "#DDB870",
        ColorRole.ON_ACCENT:             "#0C0203",
        # Glow overlays
        ColorRole.ACCENT_PRIMARY_DIM:   "rgba(255, 84, 112, 31)",
        ColorRole.ACCENT_PRIMARY_MED:   "rgba(255, 84, 112, 71)",
        ColorRole.ACCENT_SECONDARY_DIM: "rgba(212, 165, 90, 31)",
        ColorRole.ACCENT_SECONDARY_MED: "rgba(212, 165, 90, 71)",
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
