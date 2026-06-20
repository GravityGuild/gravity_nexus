from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    ac = ctx.ac
    ag = ctx.ag
    suc = ctx.suc
    err = ctx.err
    bg2 = ctx.bg2
    sz = ctx.sz
    _r = ctx.r

    return f"""/* ═══ PROGRESS BAR ═════════════════════════════════════════════════════════ */
QProgressBar {{
    background: {_r(bg2, 180)};
    border: 1px solid {_r(ac, 35)};
    border-radius: 5px;
    text-align: center;
    color: {tp};
    font-size: {sz[FontSize.SMALL]}px;
    min-height: 14px;
    max-height: 14px;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {_r(ac, 180)}, stop:1 {_r(ac, 240)});
    border-radius: 4px;
}}
QProgressBar[barColor="gold"]::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {_r(ag, 180)}, stop:1 {_r(ag, 240)});
}}
QProgressBar[barColor="success"]::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {_r(suc, 160)}, stop:1 {_r(suc, 220)});
}}
QProgressBar[barColor="danger"]::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {_r(err, 160)}, stop:1 {_r(err, 220)});
}}"""
