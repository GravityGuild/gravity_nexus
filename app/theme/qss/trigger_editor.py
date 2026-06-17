from __future__ import annotations

from theme.theme_spec import FontSize
from theme.qss.context import QssContext


def build(ctx: QssContext) -> str:
    tp = ctx.tp
    ts = ctx.ts
    tm = ctx.tm
    ac = ctx.ac
    ag = ctx.ag
    wrn = ctx.wrn
    err = ctx.err
    bg2 = ctx.bg2
    bg3 = ctx.bg3
    bg4 = ctx.bg4
    bg5 = ctx.bg5
    bg6 = ctx.bg6
    sz = ctx.sz
    _r = ctx.r

    return f"""/* ═══ TRIGGER EDITOR ═══════════════════════════════════════════════════════ */
#TriggerEditorBody {{
    background: {bg2};
}}
#TriggerEditorHeader {{
    background: {_r(bg3, 255)};
    border-bottom: 1px solid {_r(ac, 80)};
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
}}
#TriggerEditorFooter {{
    background: {bg3};
    border-top: 1px solid {_r(ac, 30)};
    border-bottom-left-radius: 10px;
    border-bottom-right-radius: 10px;
}}
/* Scroll areas and their viewports are transparent so the grey body shows through */
#TriggerEditorBody QAbstractScrollArea,
#TriggerEditorBody QAbstractScrollArea > QWidget,
#TriggerEditorBody QAbstractScrollArea > QWidget > QWidget {{
    background: transparent;
}}
#TriggerEditorBody QSplitter::handle {{
    background: {bg6};
    width: 1px;
}}
#TriggerNameInput {{
    background: {bg4};
    border: none;
    border-bottom: 1px solid {_r(ac, 40)};
    border-radius: 0px;
    color: {tp};
    font-size: {sz[FontSize.LARGE]}px;
    padding: 4px 6px;
}}
#TriggerNameInput:focus {{ border-bottom-color: {_r(ac, 120)}; }}
#CategoryBadge {{
    background: {_r(ac, 20)};
    color: {ac};
    border: 1px solid {_r(ac, 55)};
    border-radius: 10px;
    padding: 2px 10px;
    font-size: {sz[FontSize.SMALL]}px;
}}

/* Mode toggle buttons */
#ModeToggleActive {{
    background: {bg5};
    border: 1px solid {_r(ac, 90)};
    border-radius: 4px;
    color: {ac};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 3px 12px;
    min-height: {sz[FontSize.SMALL] + 6}px;
}}
#ModeToggleActive:hover {{ background: {_r(bg5, 220)}; }}
#ModeToggleInactive {{
    background: transparent;
    border: 1px solid {_r(ac, 20)};
    border-radius: 4px;
    color: {tm};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 3px 12px;
    min-height: {sz[FontSize.SMALL] + 6}px;
}}
#ModeToggleInactive:hover {{ background: {_r(ac, 12)}; color: {ts}; border-color: {_r(ac, 50)}; }}
/* Section labels — sit inside dark cards so use the light secondary text */
#SectionLabel {{
    color: {ts};
    font-size: {sz[FontSize.TINY]}px;
    font-weight: bold;
    letter-spacing: 1px;
}}
/* Column header labels */
#ConditionColumnLabel, #ActionsColumnLabel {{
    color: {ac};
    font-size: {sz[FontSize.SMALL]}px;
    font-weight: bold;
    letter-spacing: 1px;
}}
/* Operator badge buttons */
QPushButton[operator="AND"] {{
    background: rgb(60, 52, 137);
    color: #D0CCFF;
    border: 1px solid rgba(160, 155, 232, 160);
    border-radius: 4px;
    font-size: {sz[FontSize.TINY]}px;
    font-weight: bold;
    padding: 1px 2px;
    min-width: 38px;
    max-width: 38px;
    min-height: 22px;
    max-height: 22px;
}}
QPushButton[operator="OR"] {{
    background: rgb(8, 100, 78);
    color: #8EEACF;
    border: 1px solid rgba(93, 202, 165, 160);
    border-radius: 4px;
    font-size: {sz[FontSize.TINY]}px;
    font-weight: bold;
    padding: 1px 2px;
    min-width: 38px;
    max-width: 38px;
    min-height: 22px;
    max-height: 22px;
}}
QPushButton[operator="NOT"] {{
    background: rgb(140, 30, 30);
    color: #FFBBBB;
    border: 1px solid rgba(240, 149, 149, 160);
    border-radius: 4px;
    font-size: {sz[FontSize.TINY]}px;
    font-weight: bold;
    padding: 1px 2px;
    min-width: 38px;
    max-width: 38px;
    min-height: 22px;
    max-height: 22px;
}}
QPushButton[operator="WITHIN"] {{
    background: rgb(130, 100, 40);
    color: #FFD98A;
    border: 1px solid {_r(ag, 160)};
    border-radius: 4px;
    font-size: {sz[FontSize.TINY]}px;
    font-weight: bold;
    padding: 1px 2px;
    min-width: 38px;
    max-width: 38px;
    min-height: 22px;
    max-height: 22px;
}}
/* Condition summary box */
#ConditionSummary {{
    background: {_r(bg2, 220)};
    border: 1px solid {_r(ag, 70)};
    border-radius: 6px;
    color: {ag};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 8px;
}}
/* Advanced mode warning */
#AdvancedWarning {{
    background: {_r(bg2, 200)};
    border: 1px solid {_r(wrn, 70)};
    border-radius: 6px;
    color: {wrn};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 6px 10px;
}}
/* Syntax hint chips */
#HintChip {{
    background: transparent;
    border: 1px solid {_r(ac, 35)};
    border-radius: 3px;
    color: {ts};
    font-size: {sz[FontSize.TINY]}px;
    padding: 1px 5px;
    min-height: {sz[FontSize.SMALL] + 2}px;
}}
#HintChip:hover {{ background: {_r(ac, 18)}; color: {ac}; border-color: {_r(ac, 70)}; }}
/* Add condition / within dashed buttons */
#AddConditionBtn {{
    background: {bg5};
    border: 1px solid {_r(bg6, 100)};
    border-radius: 5px;
    color: {ts};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 3px 10px;
    min-height: {sz[FontSize.SMALL] + 6}px;
}}
#AddConditionBtn:hover {{ background: {_r(ac, 12)}; color: {ac}; border-color: {_r(ac, 85)}; }}
#AddCardConditionBtn {{
    background: {bg6};
    border: 1px solid {_r(bg6, 100)};
    border-radius: 5px;
    color: {ts};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 3px 10px;
    min-height: {sz[FontSize.SMALL] + 6}px;
}}
#AddCardConditionBtn:hover {{ background: {_r(ac, 12)}; color: {ac}; border-color: {_r(ac, 85)}; }}
/* Condition cards (primary event + each condition row) */
#ConditionCard {{
    background: {bg4};
    border: 1px solid {_r(ac, 40)};
    border-radius: 8px;
}}
/* Action cards */
#ActionCard {{
    background: {bg4};
    border: 1px solid {_r(ac, 40)};
    border-radius: 8px;
}}
#ActionCardHeader {{
    background: {bg5};
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    border-bottom: 1px solid {_r(ac, 25)};
}}
#ActionCardTitle {{ color: {ts}; font-size: {sz[FontSize.SMALL]}px; font-weight: bold; }}
/* Timer action card — amber accent */
#TimerActionCard {{
    background: {bg5};
    border: 1px solid {_r(ag, 65)};
    border-radius: 8px;
}}
#TimerActionCardHeader {{
    background: {bg4};
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    border-bottom: 1px solid {_r(ag, 40)};
}}
#TimerActionCardTitle {{ color: {ag}; font-size: {sz[FontSize.SMALL]}px; font-weight: bold; }}
/* Timer sub-section label */
#TimerSubSectionLabel {{
    color: {ag};
    font-size: {sz[FontSize.TINY]}px;
    font-weight: bold;
    letter-spacing: 1px;
}}
/* End trigger combo (amber tint) */
#EndTriggerCombo {{
    background: {_r(ag, 10)};
    border: 1px solid {_r(ag, 65)};
    color: {ag};
}}
/* Add action dashed buttons */
#AddActionBtn {{
    /* background: transparent;*/
    /* border: 1px dashed {_r(ac, 45)}; */
    background: {bg6};
    border: 1px solid {_r(bg6, 100)};
    border-radius: 5px;
    color: {ts};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 3px 12px;
    min-height: {sz[FontSize.SMALL] + 6}px;
}}
#AddActionBtn:hover {{ background: {_r(ac, 12)}; color: {ac}; border-color: {_r(ac, 85)}; }}
/* Small remove button (✕) */
#RemoveBtn {{
    background: transparent;
    border: none;
    color: {_r(tm, 80)};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 0;
    min-height: {sz[FontSize.SMALL] + 6}px;
    min-width: 0px;
}}
#RemoveBtn:hover {{ color: {err}; background: {_r(err, 20)}; border-radius: 3px; }}
/* On-end action chip */
#ActionChip {{
    background: {_r(ac, 15)};
    border: 1px solid {_r(ac, 45)};
    border-radius: 10px;
    color: {ac};
    font-size: {sz[FontSize.SMALL]}px;
    padding: 2px 8px;
}}"""
