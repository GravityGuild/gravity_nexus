from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    ts = ctx.ts
    ac = ctx.ac
    ag = ctx.ag
    bg2 = ctx.bg2
    display = ctx.display
    sz = ctx.sz
    _r = ctx.r

    return f"""/* ═══ TOOLTIP ══════════════════════════════════════════════════════════════ */
QToolTip {{
    background: {_r(bg2, 240)};
    border: 1px solid {_r(ac, 80)};
    border-radius: 6px;
    color: {tp};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 5px 10px;
}}
/* ═══ LABELS ═══════════════════════════════════════════════════════════════ */
QLabel {{ background: transparent; color: {tp}; }}
/* Legacy property selectors — kept for backwards compatibility */
QLabel[secondary="true"] {{ color: {ts}; font-size: {sz[FontSize.SMALL]}px; }}
QLabel[accent="gold"]    {{ color: {ag}; }}
QLabel[accent="cyan"]    {{ color: {ac}; }}
QLabel[heading="true"]   {{ font-family: "{display}"; font-size: {sz[FontSize.XL]}px; font-weight: bold; color: {tp}; }}
/* ═══ CHECK BOX ════════════════════════════════════════════════════════════ */
QCheckBox {{ color: {tp}; font-size: {sz[FontSize.SMALL]}px; spacing: 8px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 3px; border: 1px solid {_r(ac, 80)}; background: {_r(bg2, 200)}; }}
QCheckBox::indicator:hover   {{ border-color: {_r(ac, 160)}; }}
QCheckBox::indicator:checked {{ background: {_r(ac, 140)}; border-color: {_r(ac, 200)}; }}
/* ═══ SLIDER ═══════════════════════════════════════════════════════════════ */
QSlider::groove:horizontal  {{ background: {_r(bg2, 200)}; height: 6px; border-radius: 3px; border: 1px solid {_r(ac, 40)}; }}
QSlider::handle:horizontal  {{ background: {ac}; width: 16px; height: 16px; margin: -5px 0px; border-radius: 8px; border: 1px solid {_r(ac, 160)}; }}
QSlider::handle:horizontal:hover {{ background: {_r(ac, 240)}; }}
QSlider::sub-page:horizontal {{ background: {_r(ac, 120)}; border-radius: 3px; }}"""
