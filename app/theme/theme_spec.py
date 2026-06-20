"""ThemeSpec — semantic colour/font tokens and the ThemeSpec dataclass.

``ColorRole``, ``FontRole``, and ``FontSize`` are the vocabulary UI code uses to
express *intent*.  ``QssBuilder`` translates intent into concrete pixel values
and hex strings via the active ``ThemeSpec``.

Concrete theme definitions live in ``app/theme/themes/``.
No UI widget should ever import a raw hex string or a hard-coded pixel size.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


# ── Colour roles ───────────────────────────────────────────────────────────────

class ColorRole(str, Enum):
    """Semantic colour tokens.

    Widgets declare *what* a colour is for, not *what* it looks like.
    The active ThemeSpec maps each role to a concrete hex/rgba string.
    """

    # Backgrounds — 6 elevation levels; 1 = deepest (app root), 6 = most elevated (overlays)
    BG_1 = "bg_1"  # app root / window shell
    BG_2 = "bg_2"  # sidebar, nav, secondary panels
    BG_3 = "bg_3"  # primary content / page areas
    BG_4 = "bg_4"  # card faces
    BG_5 = "bg_5"  # card headers, active / elevated rows
    BG_6 = "bg_6"  # modals, dialogs, floating panels

    # Text
    TEXT_PRIMARY = "text_primary"
    TEXT_SECONDARY = "text_secondary"
    TEXT_MUTED = "text_muted"
    TEXT_DISABLED = "text_disabled"

    # Accents — primary (interactive) and secondary (decorative/titles)
    ACCENT_PRIMARY = "accent_primary"
    ACCENT_PRIMARY_DEEP = "accent_primary_deep"
    ACCENT_PRIMARY_TEXT = "accent_primary_text"  # AAA-safe on BG_CARD_ALT
    ACCENT_SECONDARY = "accent_secondary"
    ACCENT_SECONDARY_TEXT = "accent_secondary_text"  # AAA-safe on BG_CARD_ALT
    ON_ACCENT = "on_accent"  # text/icon on filled accent backgrounds

    # Glow / overlay variants
    ACCENT_PRIMARY_DIM = "accent_primary_dim"
    ACCENT_PRIMARY_MED = "accent_primary_med"
    ACCENT_SECONDARY_DIM = "accent_secondary_dim"
    ACCENT_SECONDARY_MED = "accent_secondary_med"

    # State
    SUCCESS = "success"
    WARNING = "warning"
    WARNING_TEXT = "warning_text"  # AAA-safe on all background layers
    ERROR = "error"
    ERROR_TEXT = "error_text"  # AAA-safe on all background layers


# ── Font roles ─────────────────────────────────────────────────────────────────

class FontRole(str, Enum):
    """Semantic font-family tokens."""

    BODY = "body"  # default UI font (Segoe UI)
    DISPLAY = "display"  # branded / heading font (Orbitron)
    MONO = "mono"  # monospace for live feeds / code (Consolas)


# ── Font size tokens ───────────────────────────────────────────────────────────

class FontSize(str, Enum):
    """Semantic font-size tokens.

    The underlying ``FONT_SIZE_BASE_PX`` mapping defines a base ``px`` value
    for each token at the 13 px reference scale (``QSS_BASE_PX``).
    ThemeManager scales every token proportionally when the user adjusts their
    base font-size preference.
    """

    TINY = "tiny"  # 9 px at base scale
    SMALL = "small"  # 11 px
    MEDIUM = "medium"  # 16 px  (body / reference at default scale)
    LARGE = "large"  # 15 px
    XL = "xl"  # 18 px
    HEADING = "heading"  # 22 px  (page titles)


# Authored px values for each FontSize token at the 13-px reference scale.
# QssBuilder uses these together with the user's chosen base-pt to derive the
# actual px value that goes into the generated QSS.
FONT_SIZE_BASE_PX: dict[FontSize, int] = {
    FontSize.TINY: 9,
    FontSize.SMALL: 11,
    FontSize.MEDIUM: 13,
    FontSize.LARGE: 15,
    FontSize.XL: 18,
    FontSize.HEADING: 22,
}


# ── ThemeSpec ──────────────────────────────────────────────────────────────────

@dataclass
class ThemeSpec:
    """Immutable description of a visual theme.

    Parameters
    ----------
    name:    Human-readable display name shown in the Appearance settings.
    palette: Mapping of ``ColorRole`` → CSS colour string (hex or rgba(…)).
    fonts:   Mapping of ``FontRole``  → font-family name string.
    """

    name: str
    palette: dict[ColorRole, str]
    fonts: dict[FontRole, str]

    def color(self, role: ColorRole) -> str:
        """Return the colour string for *role*."""
        return self.palette[role]

    def font_family(self, role: FontRole) -> str:
        """Return the font-family name string for *role*."""
        return self.fonts[role]

