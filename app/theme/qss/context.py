from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from theme.theme_spec import FontSize


@dataclass
class QssContext:
    # Color shortcuts (hex strings)
    tp: str    # text_primary
    ts: str    # text_secondary
    tm: str    # text_muted
    td: str    # text_disabled
    ac: str    # accent_primary
    acd: str   # accent_primary_deep
    act: str   # accent_primary_text
    ag: str    # accent_secondary
    agt: str   # accent_secondary_text
    oa: str    # on_accent
    suc: str   # success
    wrn: str   # warning
    wrnt: str  # warning_text
    err: str   # error
    errt: str  # error_text
    bg1: str   # BG_1 — app root / window shell
    bg2: str   # BG_2 — sidebar, nav, secondary panels
    bg3: str   # BG_3 — primary content / page areas
    bg4: str   # BG_4 — card faces
    bg5: str   # BG_5 — card headers, active / elevated rows
    bg6: str   # BG_6 — modals, dialogs, floating panels
    # Font shortcuts (family name strings)
    body: str
    display: str
    mono: str
    # Computed layout values
    sz: dict[FontSize, int]
    input_h: int
    # Metadata (used for the generated stylesheet header comment)
    spec_name: str
    base_pt: int
    # Helper callables
    r: Callable[[str, int], str]    # _r(hex, alpha) → rgba(r,g,b,a)
    icon_url: Callable[[str], str]  # _icon_url(filename) → QSS-safe path
