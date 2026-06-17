from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    ts = ctx.ts
    tm = ctx.tm
    td = ctx.td
    ac = ctx.ac
    acd = ctx.acd
    act = ctx.act
    ag = ctx.ag
    agt = ctx.agt
    oa = ctx.oa
    suc = ctx.suc
    wrn = ctx.wrn
    wrnt = ctx.wrnt
    err = ctx.err
    errt = ctx.errt
    display = ctx.display
    mono = ctx.mono
    sz = ctx.sz

    return f"""/* ═══════════════════════════════════════════════════════════════════════════
   SEMANTIC PROPERTY ROLES
   ─────────────────────────────────────────────────────────────────────────
   Widgets set Qt properties to declare visual intent; these rules resolve
   them to the current theme's concrete values.

   Usage (Python):
       label.setProperty("colorRole", ColorRole.SUCCESS.value)
       label.setProperty("fontScale", FontSize.SMALL.value)
       label.setProperty("fontRole",  FontRole.DISPLAY.value)
       _repolish(label)   # or use ThemedLabel which handles this automatically

   Never pass raw hex strings or px values to setStyleSheet.
   ═══════════════════════════════════════════════════════════════════════════ */
/* -- Colour roles -- */
QWidget[colorRole="text_primary"]    {{ color: {tp};   }}
QWidget[colorRole="text_secondary"]  {{ color: {ts};   }}
QWidget[colorRole="text_muted"]      {{ color: {tm};   }}
QWidget[colorRole="text_disabled"]   {{ color: {td};   }}
QWidget[colorRole="accent_cyan"]     {{ color: {ac};   }}
QWidget[colorRole="accent_cyan_deep"] {{ color: {acd}; }}
QWidget[colorRole="accent_cyan_text"] {{ color: {act}; }}
QWidget[colorRole="accent_gold"]     {{ color: {ag};   }}
QWidget[colorRole="accent_gold_text"] {{ color: {agt}; }}
QWidget[colorRole="on_accent"]       {{ color: {oa};   }}
QWidget[colorRole="success"]         {{ color: {suc};  }}
QWidget[colorRole="warning"]         {{ color: {wrn};  }}
QWidget[colorRole="warning_text"]    {{ color: {wrnt}; }}
QWidget[colorRole="error"]           {{ color: {err};  }}
QWidget[colorRole="error_text"]      {{ color: {errt}; }}
/* -- Font size roles -- */
QWidget[fontScale="tiny"]    {{ font-size: {sz[FontSize.TINY]}px;    }}
QWidget[fontScale="small"]   {{ font-size: {sz[FontSize.SMALL]}px;   }}
QWidget[fontScale="medium"]  {{ font-size: {sz[FontSize.MEDIUM]}px;  }}
QWidget[fontScale="large"]   {{ font-size: {sz[FontSize.LARGE]}px;   }}
QWidget[fontScale="xl"]      {{ font-size: {sz[FontSize.XL]}px;      }}
QWidget[fontScale="heading"] {{ font-size: {sz[FontSize.HEADING]}px; }}
/* -- Font family roles -- */
QWidget[fontRole="display"] {{ font-family: "{display}"; }}
QWidget[fontRole="mono"]    {{ font-family: "{mono}", "Courier New", monospace; }}"""
