"""Theme package — semantic tokens, spec, builder, and manager.

Typical imports::

    from theme import ThemeManager, ColorRole, FontRole, FontSize
    from theme import THEMES, DEFAULT_THEME_NAME, FONT_SIZE_OPTIONS
"""
from theme.theme_spec import (
    ColorRole,
    FontRole,
    FontSize,
    FONT_SIZE_BASE_PX,
    ThemeSpec,
)
from theme.themes import (
    THEMES,
    DEFAULT_THEME_NAME,
)
from theme.theme_manager import (
    ThemeManager,
    FONT_SIZE_OPTIONS,
    _DEFAULT_FONT_PT as DEFAULT_FONT_PT,
)

__all__ = [
    "ColorRole",
    "FontRole",
    "FontSize",
    "FONT_SIZE_BASE_PX",
    "ThemeSpec",
    "THEMES",
    "DEFAULT_THEME_NAME",
    "ThemeManager",
    "FONT_SIZE_OPTIONS",
    "DEFAULT_FONT_PT",
]
