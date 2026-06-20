from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    ag = ctx.ag
    sz = ctx.sz
    _r = ctx.r
    return f"""/* ═══ OVERLAY WINDOWS ══════════════════════════════════════════════════════ */
/* Background and border are painted in _OverlayFrame.paintEvent so that
   the opacity setting only affects the background, not child widgets. */
#BaseOverlay {{ background: transparent; border: none; }}
#OverlayHandleBar {{
    background: transparent;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}}
#OverlayHandleBar QPushButton {{ min-height: 0px; padding: 2px; }}
#ToolbarActionButton {{ min-height: 0px; padding: 2px 10px; }}
/* Badge used in overlays to highlight a count / summary */
#OverlayBadge {{
    background: {_r(ag, 40)};
    color: {ag};
    border-radius: 8px;
    padding: 3px 10px;
    font-size: {sz[FontSize.SMALL]}px;
}}"""
