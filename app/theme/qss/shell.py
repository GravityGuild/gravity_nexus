from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    ts = ctx.ts
    tm = ctx.tm
    ac = ctx.ac
    ag = ctx.ag
    err = ctx.err
    bg1 = ctx.bg1
    bg2 = ctx.bg2
    bg4 = ctx.bg4
    display = ctx.display
    sz = ctx.sz
    _r = ctx.r

    return f"""/* ═══ MAIN WINDOW ══════════════════════════════════════════════════════════ */
#AppContent {{
    background: {bg1};
    border-radius: 0px;
    border: 1px solid {_r(ac, 30)};
}}
/* ═══ TITLE BAR ════════════════════════════════════════════════════════════ */
#TitleBar {{
    background: {_r(bg2, 255)};
    border-top-left-radius: 0px;
    border-top-right-radius: 0px;
    border-bottom: 1px solid {_r(ac, 80)};
    min-height: 44px;
    max-height: 44px;
}}
#AppTitleLabel {{
    color: {ag};
    font-family: "{display}";
    font-size: {sz[FontSize.MEDIUM]}px;
    font-weight: bold;
}}
#AppSubtitleLabel {{
    color: {ts};
    font-size: {sz[FontSize.TINY]}px;
}}
#TitleBarBtn {{
    background: transparent;
    border-radius: 7px;
    color: {ts};
    font-size: {sz[FontSize.MEDIUM]}px;
    min-width: 28px;
    max-width: 28px;
    min-height: 28px;
    max-height: 28px;
    padding: 0px;
}}
#TitleBarBtn:hover {{ background: {_r(ac, 25)}; color: {tp}; }}
#TitleBarBtn[btnType="close"]:hover    {{ background: {_r(err, 35)}; color: {err}; }}
#TitleBarBtn[btnType="maximize"]:hover {{ background: {_r(ag, 25)};  color: {ag};  }}
#TitleBarBtn:pressed {{ background: {_r(ac, 45)}; }}
/* ═══ SIDEBAR ══════════════════════════════════════════════════════════════ */
#Sidebar {{
    background: {_r(bg1, 245)};
    border-right: 1px solid {_r(ac, 30)};
    min-width: 240px;
    max-width: 240px;
}}
#SidebarLogoArea {{
    background: transparent;
    border-bottom: 1px solid {_r(ac, 25)};
    padding: 6px 0px;
}}
#SidebarLogoTitle {{
    color: {ag};
    font-family: "{display}";
    font-size: {sz[FontSize.LARGE]}px;
    font-weight: bold;
}}
#SidebarLogoSub        {{ color: {ac}; font-size: {sz[FontSize.TINY]}px; }}
#SidebarSectionLabel   {{ color: {ts}; font-size: {sz[FontSize.TINY]}px;  font-weight: bold; padding: 4px 18px 2px 18px; }}
#ParseStatusWidget {{
    background: {_r(bg4, 180)};
    border: 1px solid {_r(ac, 30)};
    border-radius: 8px;
    margin: 6px 12px;
    padding: 6px 10px;
}}
#ParseStatusLabel {{ color: {ts}; font-size: {sz[FontSize.SMALL]}px; }}
#ProfileUsername  {{ color: {tp}; font-size: {sz[FontSize.SMALL]}px; }}
#ProfilePopupHeader {{ color: {ts}; font-size: {sz[FontSize.SMALL]}px; }}
#ProfilePopupName   {{ color: {tp}; font-size: {sz[FontSize.MEDIUM]}px; font-weight: bold; }}
#ProfilePopupSep    {{ background: {_r(ac, 30)}; }}
/* ═══ STATUS BAR ═══════════════════════════════════════════════════════════ */
#StatusBar {{
    background: {_r(bg1, 200)};
    border-top: 1px solid {_r(ac, 30)};
    border-bottom-left-radius: 0px;
    border-bottom-right-radius: 0px;
    min-height: 28px;
    max-height: 28px;
    padding: 0px 14px;
}}
#StatusBarText    {{ color: {ts};          font-size: {sz[FontSize.SMALL]}px; }}
#StatusBarVersion {{ color: {_r(tm, 60)};  font-size: {sz[FontSize.SMALL]}px; }}
#StatusBarSeparator {{ background: {_r(ac, 30)}; }}
/* ═══ UPDATE BANNER ════════════════════════════════════════════════════════ */
#UpdateBanner {{
    background: {_r(bg2, 220)};
    border: 1px solid {_r(ag, 130)};
    border-radius: 10px;
    margin: 4px 10px;
}}
#UpdateBanner QPushButton {{ padding: 6px 8px; }}
#UpdateBannerLabel {{ color: {ag}; font-size: {sz[FontSize.SMALL]}px; font-weight: bold; }}
#UpdateBannerLabel[state="downloading"] {{ font-weight: normal; }}"""
