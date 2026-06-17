"""Theme registry — add a new file under themes/ and register it here.

To add a theme:
    1. Create ``app/theme/themes/my_theme.py`` defining a ``ThemeSpec``
    2. Import it below and add an entry to ``THEMES``
"""
from __future__ import annotations

from theme.theme_spec import ThemeSpec
from theme.themes.crimson import CRIMSON_THEME
from theme.themes.default import DEFAULT_THEME
from theme.themes.steel import STEEL_THEME
from theme.themes.twilight import TWILIGHT_THEME
from theme.themes.verdant import VERDANT_THEME

DEFAULT_THEME_NAME: str = "default"

THEMES: dict[str, ThemeSpec] = {
    "default":  DEFAULT_THEME,
    "crimson":  CRIMSON_THEME,
    "steel":    STEEL_THEME,
    "twilight": TWILIGHT_THEME,
    "verdant":  VERDANT_THEME,
}
