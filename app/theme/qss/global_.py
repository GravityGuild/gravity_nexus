from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    body = ctx.body
    sz = ctx.sz
    ac = ctx.ac
    _r = ctx.r
    return f"""/* ═══ GLOBAL ════════════════════════════════════════════════════════════════ */
QWidget {{
    background-color: transparent;
    color: {tp};
    font-family: "{body}";
    font-size: {sz[FontSize.MEDIUM]}px;
    border: none;
    selection-background-color: {_r(ac, 80)};
    selection-color: {tp};
}}"""
