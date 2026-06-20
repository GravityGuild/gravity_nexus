"""
EQSpells — builds the four lookup dictionaries used by parsers.

Mirrors EQSpells.cs / BuildSpellInfo().

Dictionary keys are the exact strings EverQuest prints in the log;
values are lists of matching Spell objects (one message can map to
multiple spells that share the same text).
"""

from __future__ import annotations

from typing import Dict, List

from models import Spell, SpellType

SPACE_YOU = " You "

_INVIS_MESSAGE = " fades away"


class EQSpells:
    def __init__(self, spells: List[Spell]) -> None:
        # keyed by cast_on_you text  → spells that produce it
        self.cast_on_you: Dict[str, List[Spell]] = {}
        # keyed by cast_on_other text → spells that produce it
        self.cast_on_other: Dict[str, List[Spell]] = {}
        # keyed by spell_fades text   → spells that produce it
        self.worn_off: Dict[str, List[Spell]] = {}
        # keyed by spell name         → spells with that name
        self.you_cast: Dict[str, List[Spell]] = {}
        # flat name → spell for direct lookup
        self.all_spells: Dict[str, Spell] = {}

        self._build(spells)

    # ------------------------------------------------------------------

    def _add(self, d: Dict[str, List[Spell]], key: str, spell: Spell) -> None:
        if key not in d:
            d[key] = []
        d[key].append(spell)

    def _build(self, spells: List[Spell]) -> None:
        for spell in spells:
            if spell.name and spell.name not in self.all_spells:
                self.all_spells[spell.name] = spell

            if spell.cast_on_other:
                # skip invis messages — can't tell gate apart from invis
                if _INVIS_MESSAGE not in spell.cast_on_other:
                    self._add(self.cast_on_other, spell.cast_on_other, spell)

            if spell.name and spell.classes:
                self._add(self.you_cast, spell.name, spell)

            if spell.cast_on_you:
                # skip self-only spells that share a cast_on_you with others
                if spell.cast_on_you in self.cast_on_you:
                    if not (spell.classes and spell.spell_type == SpellType.Self):
                        self._add(self.cast_on_you, spell.cast_on_you, spell)
                else:
                    self._add(self.cast_on_you, spell.cast_on_you, spell)

            if spell.spell_fades:
                self._add(self.worn_off, spell.spell_fades, spell)