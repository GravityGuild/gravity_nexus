from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    ac = ctx.ac
    bg2 = ctx.bg2
    sz = ctx.sz
    _r = ctx.r

    return f"""/* ═══ TIMER TREE ════════════════════════════════════════════════════════════ */
#TimerTree {{
    background: {_r(bg2, 160)};
    border: 1px solid {_r(ac, 35)};
    border-radius: 6px;
    outline: none;
    font-size: {sz[FontSize.SMALL]}px;
}}
#TimerTree::item {{
    padding: 2px 4px;
    border-radius: 4px;
    min-height: 30px;
}}

#TimerTree::branch {{ background: transparent; }}
#TimerTreeReadonly {{
    background: {_r(bg2, 160)};
    border: 1px solid {_r(ac, 35)};
    border-radius: 6px;
    outline: none;
    font-size: {sz[FontSize.SMALL]}px;
}}
#TimerTreeReadonly::item {{
    padding: 2px 4px;
    min-height: 30px;
}}
#TimerTreeReadonly::branch {{
    background: transparent;
}}"""
