"""Default theme — deep-space navy with cyan and gold accents."""
from __future__ import annotations

from theme.theme_spec import ColorRole, FontRole, ThemeSpec

DEFAULT_THEME = ThemeSpec(
    name="Default",
    palette={
        # Backgrounds
        ColorRole.BG_1: "#03060F",
        ColorRole.BG_2: "#081330",
        ColorRole.BG_3: "#0C1B3D",
        ColorRole.BG_4: "#11244A",
        ColorRole.BG_5: "#1B3566",
        ColorRole.BG_6: "#254682",
        # Text
        ColorRole.TEXT_PRIMARY:   "#F2F6FC",
        ColorRole.TEXT_SECONDARY: "#C2CEE6",
        ColorRole.TEXT_MUTED:     "#A2B2D2",
        ColorRole.TEXT_DISABLED:  "rgba(162, 178, 210, 115)",
        # Accents
        ColorRole.ACCENT_PRIMARY:        "#57C7FF",
        ColorRole.ACCENT_PRIMARY_DEEP:   "#306B8D",
        ColorRole.ACCENT_PRIMARY_TEXT:   "#75D2FF",
        ColorRole.ACCENT_SECONDARY:      "#D8B878",
        ColorRole.ACCENT_SECONDARY_TEXT: "#E0C28F",
        ColorRole.ON_ACCENT:             "#03060F",
        # Glow overlays
        ColorRole.ACCENT_PRIMARY_DIM:   "rgba(87, 199, 255, 31)",
        ColorRole.ACCENT_PRIMARY_MED:   "rgba(87, 199, 255, 71)",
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
