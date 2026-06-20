"""QssBuilder — generates the application stylesheet from a ThemeSpec.

The *entire* visual definition lives in ``app/theme/qss/``.  To change how the
app looks:

* Swap the active ``ThemeSpec``    → colour / font changes
* Adjust ``base_pt``               → font-scale changes
* Edit a file in ``app/theme/qss/`` → shape / layout / structural changes

**No widget may call ``setStyleSheet``.**
Widgets express styling intent via ``setObjectName`` and ``setProperty``,
and the rules in ``app/theme/qss/property_roles.py`` make them look correct
automatically.
"""
from __future__ import annotations

from utils.resource_utils import get_asset

from theme.theme_spec import (
    FONT_SIZE_BASE_PX,
    ColorRole,
    FontRole,
    FontSize,
    ThemeSpec,
)
from theme.qss import QssContext, collect


def _icon_url(filename: str) -> str:
    """Return a forward-slash absolute path suitable for use inside QSS url()."""
    return str(get_asset(f"icons/{filename}")).replace("\\", "/")


# Reference authored scale — the px values in FONT_SIZE_BASE_PX were written
# assuming a 13-px UI base font (matching the original styles.qss).
QSS_BASE_PX: int = 13


def _px(authored: int, scale: float, min_px: int = 8) -> int:
    """Scale *authored* px by *scale*, clamping to *min_px*."""
    return max(min_px, round(authored * scale))


def _font_sizes(scale: float) -> dict[FontSize, int]:
    """Return a mapping of every FontSize token → scaled px value."""
    return {fs: _px(base, scale) for fs, base in FONT_SIZE_BASE_PX.items()}


def _r(hex_color: str, alpha: int) -> str:
    """Convert a solid hex (#RRGGBB) colour to rgba(r, g, b, alpha)."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha})"


class QssBuilder:
    """Builds the complete application QSS from a ThemeSpec and a font scale."""

    @staticmethod
    def build(spec: ThemeSpec, base_pt: int, use_orbitron_headings: bool = True) -> str:
        """Return the full application QSS string.

        Parameters
        ----------
        spec:
            The active ThemeSpec that supplies all colour and font values.
        base_pt:
            User-chosen base font size in points.  All ``font-size`` values
            are scaled relative to the authored 13-px reference scale.
        use_orbitron_headings:
            When False, the body font is used for heading elements instead of
            the Orbitron display font.
        """
        scale = base_pt / QSS_BASE_PX
        sz = _font_sizes(scale)
        p = spec.palette
        f = spec.fonts

        body = f[FontRole.BODY]
        display = f[FontRole.DISPLAY] if use_orbitron_headings else body
        mono = f[FontRole.MONO]

        ctx = QssContext(
            tp=p[ColorRole.TEXT_PRIMARY],
            ts=p[ColorRole.TEXT_SECONDARY],
            tm=p[ColorRole.TEXT_MUTED],
            td=p[ColorRole.TEXT_DISABLED],
            ac=p[ColorRole.ACCENT_PRIMARY],
            acd=p[ColorRole.ACCENT_PRIMARY_DEEP],
            act=p[ColorRole.ACCENT_PRIMARY_TEXT],
            ag=p[ColorRole.ACCENT_SECONDARY],
            agt=p[ColorRole.ACCENT_SECONDARY_TEXT],
            oa=p[ColorRole.ON_ACCENT],
            suc=p[ColorRole.SUCCESS],
            wrn=p[ColorRole.WARNING],
            wrnt=p[ColorRole.WARNING_TEXT],
            err=p[ColorRole.ERROR],
            errt=p[ColorRole.ERROR_TEXT],
            bg1=p[ColorRole.BG_1],
            bg2=p[ColorRole.BG_2],
            bg3=p[ColorRole.BG_3],
            bg4=p[ColorRole.BG_4],
            bg5=p[ColorRole.BG_5],
            bg6=p[ColorRole.BG_6],
            body=body,
            display=display,
            mono=mono,
            sz=sz,
            input_h=max(24, round(30 * scale)),
            spec_name=spec.name,
            base_pt=base_pt,
            r=_r,
            icon_url=_icon_url,
        )
        return collect(ctx)
