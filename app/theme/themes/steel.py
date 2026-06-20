"""Steel theme — cool dark greys with cyan and gold accents.

All text/state colour roles meet WCAG Level AAA (≥7:1) contrast against
BG_CARD_ALT (#2B3036, L≈0.029), the most challenging background layer.
"""
from __future__ import annotations

from theme.theme_spec import ColorRole, FontRole, ThemeSpec

STEEL_THEME = ThemeSpec(
    name="Steel",
    palette={
        # Backgrounds — darkest to lightest
        ColorRole.BG_1: "#0E1012",
        ColorRole.BG_2: "#181C20",
        ColorRole.BG_3: "#1D2124",
        ColorRole.BG_4: "#222629",
        ColorRole.BG_5: "#2B3036",
        ColorRole.BG_6: "#343A43",
        # Text — cool light greys; all ≥7:1 on BG_CARD_ALT
        ColorRole.TEXT_PRIMARY:   "#ECEDEF",          # L≈0.86 → ~11.1:1
        ColorRole.TEXT_SECONDARY: "#C6C9D1",          # L≈0.58 →  ~8.0:1
        ColorRole.TEXT_MUTED:     "#C0C3CC",          # L≈0.55 →  ~7.5:1
        ColorRole.TEXT_DISABLED:  "rgba(192, 195, 204, 115)",
        # Accents — cyan (primary) and gold (secondary) from Default theme
        ColorRole.ACCENT_PRIMARY:        "#57C7FF",
        ColorRole.ACCENT_PRIMARY_DEEP:   "#306B8D",
        ColorRole.ACCENT_PRIMARY_TEXT:   "#75D2FF",   # L≈0.57 →  ~7.9:1
        ColorRole.ACCENT_SECONDARY:      "#D8B878",
        ColorRole.ACCENT_SECONDARY_TEXT: "#E0C28F",   # L≈0.56 →  ~7.8:1
        ColorRole.ON_ACCENT:             "#0E1012",
        # Glow overlays
        ColorRole.ACCENT_PRIMARY_DIM:   "rgba(87, 199, 255, 31)",
        ColorRole.ACCENT_PRIMARY_MED:   "rgba(87, 199, 255, 71)",
        ColorRole.ACCENT_SECONDARY_DIM: "rgba(216, 184, 120, 31)",
        ColorRole.ACCENT_SECONDARY_MED: "rgba(216, 184, 120, 71)",
        # State — same values as Default; all ≥7:1 on BG_CARD_ALT
        ColorRole.SUCCESS:      "#6EE0A0",            # L≈0.59 →  ~8.1:1
        ColorRole.WARNING:      "#F2A154",
        ColorRole.WARNING_TEXT: "#F7BD8A",            # L≈0.58 →  ~8.0:1
        ColorRole.ERROR:        "#FF6B6B",
        ColorRole.ERROR_TEXT:   "#FFB3B3",            # L≈0.57 →  ~7.8:1
    },
    fonts={
        FontRole.BODY:    "Segoe UI",
        FontRole.DISPLAY: "Orbitron",
        FontRole.MONO:    "Consolas",
    },
)
