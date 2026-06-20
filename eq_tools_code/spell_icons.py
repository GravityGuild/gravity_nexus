"""
Spell icon loader — mirrors SpellIcons.cs and the icon-crop logic in SpellExtensions.Map().

The 7 TGA sprite sheets (spells01.tga … spells07.tga) each contain a 6×6 grid
of 40×40 pixel icons.  The spell_icon field in spells_us.txt is a flat index
that encodes which sheet and which cell to use:

    sheet_number = int(spell_icon / 36) + 1    # 1–7
    cell_index   = spell_icon % 36
    row          = floor((cell_index + 6) / 6) # 1-based
    col          = (cell_index % 6) + 1        # 1-based
    x            = (col - 1) * 40
    y            = (row - 1) * 40

Spells whose spell_icon maps outside sheets 1–7 have no icon (HasSpellIcon == False
in the C# code) and are treated as internal/invalid spells.

Requires Pillow:  pip install Pillow
"""

from __future__ import annotations

import math
import os
from typing import Dict, Optional

from PIL import Image

_SHEET_COUNT = 7
_CELL_SIZE = 40
_CELLS_PER_ROW = 6
_CELLS_PER_SHEET = 36  # 6 × 6


class SpellIcons:
    def __init__(self, spells_folder: str) -> None:
        """
        Load all TGA sheets from *spells_folder*.

        spells_folder should point to the directory containing
        spells01.tga … spells07.tga  (EQTool/Spells/ in the C# project).
        """
        self._sheets: Dict[int, Image.Image] = {}
        for sheet_num in range(1, _SHEET_COUNT + 1):
            path = os.path.join(spells_folder, f"spells{sheet_num:02d}.tga")
            if os.path.exists(path):
                self._sheets[sheet_num] = Image.open(path).convert("RGBA")

    # ------------------------------------------------------------------

    def has_icon(self, spell_icon: int) -> bool:
        """Return True when spell_icon maps to a loaded sheet (mirrors HasSpellIcon)."""
        sheet_num = int(spell_icon / 36) + 1
        return 1 <= sheet_num <= _SHEET_COUNT and sheet_num in self._sheets

    def get_icon(self, spell_icon: int) -> Optional[Image.Image]:
        """
        Crop and return the 40×40 icon for the given spell_icon index.
        Returns None if the index falls outside the valid range.
        """
        sheet_num = int(spell_icon / 36) + 1
        if sheet_num < 1 or sheet_num > _SHEET_COUNT:
            return None
        sheet = self._sheets.get(sheet_num)
        if sheet is None:
            return None

        cell_index = spell_icon % _CELLS_PER_SHEET
        row = math.floor((cell_index + _CELLS_PER_ROW) / _CELLS_PER_ROW)  # 1-based
        col = (cell_index % _CELLS_PER_ROW) + 1                            # 1-based
        x = (col - 1) * _CELL_SIZE
        y = (row - 1) * _CELL_SIZE

        return sheet.crop((x, y, x + _CELL_SIZE, y + _CELL_SIZE))
