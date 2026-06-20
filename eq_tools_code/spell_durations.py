"""
Spell duration calculations and level-matching helpers.

Mirrors SpellDurations.cs (the static portions that don't need
FightHistory or ActivePlayer state).
"""

from __future__ import annotations

import math
from typing import List, Optional

from models import PlayerClasses, Spell


def match_closest_level_to_spell(
    spells: List[Spell],
    player_class: Optional[PlayerClasses],
    player_level: Optional[int],
) -> Optional[Spell]:
    """Return the spell whose class level is closest to the player's level."""
    if player_class is not None and player_level is not None:
        smallest_delta = player_level
        closest: Optional[Spell] = None
        for spell in spells:
            for lvl in spell.classes.values():
                delta = abs(lvl - player_level)
                if delta < smallest_delta:
                    closest = spell
                    smallest_delta = delta
        if closest is not None:
            return closest

    # fall back: first spell that has a class level in [1, 60]
    for spell in spells:
        for lvl in spell.classes.values():
            if 0 < lvl <= 60:
                return spell

    return spells[0] if spells else None


def _resolve_level(
    spell: Spell,
    player_class: Optional[PlayerClasses],
    player_level: Optional[int],
) -> int:
    """Resolve the effective caster level to use for duration math."""
    if player_class is not None and player_level is not None:
        class_level = spell.classes.get(player_class)
        if class_level is not None:
            return max(player_level, class_level)

    if player_level is not None:
        # pick highest class level in the spell, clamped by player level
        for lvl in sorted(spell.classes.values(), reverse=True):
            return max(player_level, lvl)
        best = player_level
        for lvl in spell.classes.values():
            delta = abs(lvl - best)
            if delta < best:
                best = delta
        return best

    level = next(iter(spell.classes.values()), None)
    if level is None or level <= 0:
        level = player_level if player_level else 30
    if level <= 0:
        level = 30
    return level


def get_duration_in_seconds(
    spell: Spell,
    player_class: Optional[PlayerClasses] = None,
    player_level: Optional[int] = None,
) -> int:
    """Return the buff duration in seconds for the given player."""
    duration = spell.buff_duration
    level = _resolve_level(spell, player_class, player_level)
    formula = spell.buff_duration_formula

    if formula == 0:
        ticks = 0
    elif formula == 1:
        ticks = min(math.ceil(level / 2.0), duration)
    elif formula == 2:
        ticks = min(math.ceil(level / 5.0 * 3), duration)
    elif formula == 3:
        ticks = min(level * 30, duration)
    elif formula == 4:
        ticks = duration if duration != 0 else 50
    elif formula == 5:
        ticks = duration if duration != 0 else 3
    elif formula == 6:
        ticks = min(math.ceil(level / 2.0), duration)
    elif formula == 7:
        ticks = min(level, duration)
    elif formula == 8:
        ticks = min(level + 10, duration)
    elif formula == 9:
        ticks = min(level * 2 + 10, duration)
    elif formula == 10:
        ticks = min(level * 3 + 10, duration)
    elif formula in (11, 12, 15):
        ticks = duration
    elif formula == 50:
        ticks = 72000
    elif formula == 3600:
        ticks = duration if duration != 0 else 3600
    else:
        ticks = duration

    return ticks * 6  # each tick is 6 seconds
