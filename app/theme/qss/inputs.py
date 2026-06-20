from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    ts = ctx.ts
    tm = ctx.tm
    td = ctx.td
    ac = ctx.ac
    bg1 = ctx.bg1
    bg2 = ctx.bg2
    bg4 = ctx.bg4
    bg5 = ctx.bg5
    mono = ctx.mono
    sz = ctx.sz
    input_h = ctx.input_h
    _r = ctx.r
    _icon_url = ctx.icon_url

    return f"""/* ═══ LINE EDIT ════════════════════════════════════════════════════════════ */
QLineEdit {{
    background: {_r(bg2, 200)};
    border: 1px solid {_r(ac, 45)};
    border-radius: 6px;
    color: {tp};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 5px 10px;
    selection-background-color: {_r(ac, 80)};
}}
QLineEdit:focus    {{ border-color: {_r(ac, 160)}; background: {_r(bg4, 220)}; }}
QLineEdit:hover    {{ border-color: {_r(ac, 90)}; }}
QLineEdit:disabled {{ color: {td}; border-color: {_r(ac, 20)}; }}
/* ═══ SEARCH BOX ═══════════════════════════════════════════════════════════ */
#SearchBox {{
    background: {_r(bg2, 200)};
    border: 1px solid {_r(ac, 45)};
    border-radius: 6px;
}}
#SearchBoxEdit {{
    background: transparent;
    border: none;
    color: {tp};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 0;
}}
#SearchBoxIcon {{
    color: {tm};
    font-size: {sz[FontSize.LARGE]}px;
    background: transparent;
}}
#SearchBoxClearBtn {{
    background: transparent;
    border: none;
    color: {_r(tm, 120)};
    font-size: {sz[FontSize.TINY]}px;
    padding: 0;
}}
#SearchBoxClearBtn:hover {{ color: {tp}; }}
/* ═══ POPUP SEARCH BAR ═════════════════════════════════════════════════════ */
#PopupSearchBar {{ background: transparent; }}
#PopupSuggestionList {{
    background: transparent;
    border: none;
    outline: none;
    padding: 4px 0;
}}
#PopupSuggestionList::item {{
    color: {tp};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 6px 14px;
    border-radius: 4px;
    min-height: 22px;
}}
#PopupSuggestionList::item:hover    {{ background: {_r(ac, 28)}; }}
#PopupSuggestionList::item:selected {{ background: {_r(ac, 55)}; color: {tp}; }}
/* ═══ COMBO BOX ════════════════════════════════════════════════════════════ */
QComboBox {{
    background: {_r(bg2, 200)};
    border: 1px solid {_r(ac, 45)};
    border-radius: 6px;
    color: {tp};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 5px 10px;
    min-height: {input_h}px;
}}
QComboBox:hover {{ border-color: {_r(ac, 90)}; }}
QComboBox:focus {{ border-color: {_r(ac, 160)}; }}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 28px;
    border-left: 1px solid {_r(ac, 30)};
    border-radius: 0px 6px 6px 0px;
}}
QComboBox::down-arrow {{ width: 0px; height: 0px; }}
QComboBox QAbstractItemView {{
    background: {_r(bg2, 245)};
    border: 1px solid {_r(ac, 80)};
    border-radius: 6px;
    color: {tp};
    selection-background-color: {_r(ac, 60)};
    padding: 4px;
}}
QComboBox QAbstractItemView::item       {{ padding: 6px 10px; border-radius: 4px; min-height: 26px; }}
QComboBox QAbstractItemView::item:hover {{ background: {_r(ac, 35)}; }}
/* ═══ PLAIN TEXT EDIT ══════════════════════════════════════════════════════ */
QPlainTextEdit {{
    background: {_r(bg1, 200)};
    color: {ts};
    font-family: "{mono}", "Courier New", monospace;
    font-size: {sz[FontSize.SMALL]}px;
    border: 1px solid {_r(tm, 40)};
    border-radius: 4px;
    padding: 6px;
}}
/* ═══ SPIN BOX ═════════════════════════════════════════════════════════════ */
QSpinBox {{
    background: {_r(bg2, 200)};
    border: 1px solid {_r(ac, 45)};
    border-radius: 6px;
    color: {tp};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 4px 8px;
    min-height: {input_h}px;
}}
QSpinBox:focus  {{ border-color: {_r(ac, 160)}; }}
QSpinBox:hover  {{ border-color: {_r(ac, 90)};  }}
QSpinBox::up-button {{
    width: 18px;
    border-left: 1px solid {_r(ac, 30)};
    border-bottom: 1px solid {_r(ac, 20)};
    background: {_r(bg5, 160)};
    border-radius: 0px;
    subcontrol-origin: border;
    subcontrol-position: top right;
}}
QSpinBox::down-button {{
    width: 18px;
    border-left: 1px solid {_r(ac, 30)};
    background: {_r(bg5, 160)};
    border-radius: 0px;
    subcontrol-origin: border;
    subcontrol-position: bottom right;
}}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background: {_r(ac, 35)}; }}
QSpinBox::up-arrow {{
    image: url("{_icon_url("arrow_up.svg")}");
    width: 8px;
    height: 6px;
}}
QSpinBox::down-arrow {{
    image: url("{_icon_url("arrow_down.svg")}");
    width: 8px;
    height: 6px;
}}"""
