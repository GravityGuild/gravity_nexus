from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    ts = ctx.ts
    ac = ctx.ac
    bg2 = ctx.bg2
    bg4 = ctx.bg4
    bg5 = ctx.bg5
    sz = ctx.sz
    _r = ctx.r

    return f"""/* ═══ SETTINGS CARD ════════════════════════════════════════════════════════ */
#SettingsCard {{
    background: {bg4};
    border: 1px solid {_r(ac, 45)};
    border-radius: 10px;
}}
#SettingsCardHeader {{
    background: {bg2};
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    border-bottom: 1px solid {_r(ac, 30)};
    padding: 10px 16px;
    min-height: 46px;
}}
#SettingsCardTitle    {{ color: {tp}; font-size: {sz[FontSize.MEDIUM]}px; font-weight: bold; }}
#SettingsCardSubtitle {{ color: {ts}; font-size: {sz[FontSize.SMALL]}px; }}
#SettingsCardBody     {{ background: transparent; padding: 14px 16px; }}
/* ═══ TOOL CARD ════════════════════════════════════════════════════════════ */
#ToolCard {{
    background: {_r(bg4, 210)};
    border: 1px solid {_r(ac, 45)};
    border-radius: 10px;
}}
#ToolCardHeader {{
    background: {_r(bg4, 160)};
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    border-bottom: 1px solid {_r(ac, 30)};
    min-height: 50px;
}}
#ToolCardHeader:hover    {{ background: {_r(bg5, 210)}; }}
#ToolCardChevron         {{ color: {ac}; font-size: {sz[FontSize.SMALL]}px; }}
#ToolCardTitle           {{ color: {tp}; font-size: {sz[FontSize.MEDIUM]}px; font-weight: bold; }}
#ToolCardDescription     {{ color: {ts}; font-size: {sz[FontSize.SMALL]}px; }}
#ToolCardBody            {{ background: transparent; }}
#ToolCardTabs            {{ background: transparent; border: none; }}
#ToolCardTabs::pane      {{ background: transparent; border: none; border-top: 1px solid {_r(ac, 25)}; }}
#ToolCardTabs QTabBar::tab {{
    background: transparent;
    color: {ts};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 7px 18px;
    border: none;
    border-bottom: 2px solid transparent;
    min-width: 80px;
}}
#ToolCardTabs QTabBar::tab:hover    {{ color: {tp}; border-bottom: 2px solid {_r(ac, 60)}; }}
#ToolCardTabs QTabBar::tab:selected {{ color: {ac}; font-weight: bold; border-bottom: 2px solid {ac}; }}"""
