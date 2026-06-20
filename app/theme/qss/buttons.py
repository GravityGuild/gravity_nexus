from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    td = ctx.td
    ac = ctx.ac
    oa = ctx.oa
    err = ctx.err
    bg4 = ctx.bg4
    bg5 = ctx.bg5
    ts = ctx.ts
    sz = ctx.sz
    input_h = ctx.input_h
    _r = ctx.r

    return f"""/* ═══ BUTTONS ══════════════════════════════════════════════════════════════ */
QPushButton {{
    background: {_r(bg5, 200)};
    border: 1px solid {_r(ac, 55)};
    border-radius: 6px;
    color: {tp};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 6px 18px;
    min-height: {input_h}px;
}}
QPushButton:hover    {{ background: {_r(ac, 35)};  border-color: {_r(ac, 120)}; }}
QPushButton:pressed  {{ background: {_r(ac, 55)};  border-color: {ac}; }}
QPushButton:disabled {{ background: {_r(bg4, 80)}; border-color: {_r(ac, 20)}; color: {td}; }}
QPushButton[variant="primary"] {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {_r(ac, 200)}, stop:1 {_r(ac, 220)});
    border: 1px solid {_r(ac, 160)};
    color: {oa};
    font-weight: bold;
}}
QPushButton[variant="primary"]:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {_r(ac, 220)}, stop:1 {_r(ac, 245)});
}}
QPushButton[variant="primary"]:pressed  {{ background: {_r(ac, 245)}; }}
QPushButton[variant="secondary"] {{
    background: {_r(ac, 35)};
    border: 1px solid {_r(ac, 140)};
    color: {tp};
}}
QPushButton[variant="secondary"]:hover  {{ background: {_r(ac, 60)}; border-color: {_r(ac, 200)}; }}
QPushButton[variant="danger"] {{
    background: {_r(err, 40)};
    border: 1px solid {_r(err, 120)};
    color: {err};
}}
QPushButton[variant="danger"]:hover {{ background: {_r(err, 70)}; border-color: {_r(err, 200)}; color: {tp}; }}
QPushButton[variant="ghost"] {{ background: transparent; border-color: transparent; color: {ts}; padding: 2px 6px; }}
QPushButton[variant="ghost"]:hover {{ background: {_r(ac, 18)}; border-color: {_r(ac, 40)}; color: {ac}; }}
QPushButton[variant="icon"] {{ padding: 0px; min-height: 0px; min-width: 0px; }}
QPushButton[variant="icon"]:hover   {{ background: {_r(ac, 35)};  border-color: {_r(ac, 120)}; }}
QPushButton[variant="icon"]:pressed {{ background: {_r(ac, 55)};  border-color: {ac}; }}"""
