from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    ts = ctx.ts
    ac = ctx.ac
    ag = ctx.ag
    bg1 = ctx.bg1
    display = ctx.display
    sz = ctx.sz
    _r = ctx.r

    return f"""/* ═══ PAGE TABS ════════════════════════════════════════════════════════════ */
#PageTabs            {{ background: transparent; border: none; }}
#PageTabs::pane      {{ background: transparent; border: none; border-top: 1px solid {_r(ac, 25)}; }}
#PageTabs QTabBar::tab {{
    background: transparent;
    color: {ts};
    font-size: {sz[FontSize.MEDIUM]}px;
    padding: 8px 20px;
    border: none;
    border-bottom: 2px solid transparent;
    min-width: 90px;
}}
#PageTabs QTabBar::tab:hover    {{ color: {tp}; border-bottom: 2px solid {_r(ac, 60)}; }}
#PageTabs QTabBar::tab:selected {{ color: {ac}; font-weight: bold; border-bottom: 2px solid {ac}; }}
/* ═══ SECTION HEADER ═══════════════════════════════════════════════════════ */
#SectionHeader {{ color: {ac}; font-size: {sz[FontSize.SMALL]}px; font-weight: bold; }}
/* ═══ PAGES ════════════════════════════════════════════════════════════════ */
#PageWrapper  {{ background: transparent; }}
#PageTitle    {{ color: {ag}; font-family: "{display}"; font-size: {sz[FontSize.XL]}px; font-weight: bold; }}
#PageSubtitle {{ color: {ts}; font-size: {sz[FontSize.SMALL]}px; }}
/* ═══ ABOUT PAGE ═══════════════════════════════════════════════════════════ */
#AboutTitle {{
    font-family: "{display}";
    font-size: {sz[FontSize.HEADING]}px;
    color: {ag};
    font-weight: bold;
}}
/* ═══ OVERLAY PREVIEW ══════════════════════════════════════════════════════ */
#OverlayPreviewPanel {{
    background: {_r(bg1, 220)};
    border: 1px solid {_r(ac, 55)};
    border-radius: 10px;
}}"""
