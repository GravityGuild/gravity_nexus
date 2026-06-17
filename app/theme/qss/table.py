from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    ts = ctx.ts
    ac = ctx.ac
    bg2 = ctx.bg2
    bg5 = ctx.bg5
    sz = ctx.sz
    _r = ctx.r

    return f"""/* ═══ TABLE ════════════════════════════════════════════════════════════════ */
QTableWidget {{
    background: {_r(bg2, 160)};
    border: 1px solid {_r(ac, 35)};
    border-radius: 6px;
    gridline-color: {_r(ac, 20)};
    color: {tp};
    font-size: {sz[FontSize.SMALL]}px;
}}
QTableWidget::item          {{ padding: 6px 10px; border: none; }}
QTableWidget::item:selected {{ background: {_r(ac, 55)}; color: {tp}; }}
QTableWidget::item:hover    {{ background: {_r(ac, 28)}; }}
QHeaderView::section {{
    background: {_r(bg5, 200)};
    color: {ts};
    font-size: {sz[FontSize.SMALL]}px;
    font-weight: bold;
    padding: 7px 10px;
    border: none;
    border-bottom: 1px solid {_r(ac, 40)};
}}
QHeaderView::section:hover {{ background: {_r(ac, 25)}; color: {tp}; }}"""
