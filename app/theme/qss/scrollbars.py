from __future__ import annotations

from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    ac = ctx.ac
    bg1 = ctx.bg1
    _r = ctx.r
    return f"""/* ═══ SCROLL BARS ══════════════════════════════════════════════════════════ */
QScrollBar:vertical   {{ background: {_r(bg1, 120)}; width:  8px; border-radius: 4px; margin: 2px; }}
QScrollBar:horizontal {{ background: {_r(bg1, 120)}; height: 8px; border-radius: 4px; margin: 2px; }}
QScrollBar::handle:vertical   {{ background: {_r(ac, 80)};  border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:horizontal {{ background: {_r(ac, 80)};  border-radius: 4px; min-width:  30px; }}
QScrollBar::handle:vertical:hover   {{ background: {_r(ac, 140)}; }}
QScrollBar::handle:horizontal:hover {{ background: {_r(ac, 140)}; }}
QScrollBar::add-line:vertical   {{ height: 0px; }}
QScrollBar::sub-line:vertical   {{ height: 0px; }}
QScrollBar::add-line:horizontal {{ width:  0px; }}
QScrollBar::sub-line:horizontal {{ width:  0px; }}
/* ═══ SCROLL AREA ══════════════════════════════════════════════════════════ */
QScrollArea {{ background: transparent; border: none; }}"""
