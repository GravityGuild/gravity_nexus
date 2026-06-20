"""
Log-line parsers — one per EQ message category.

Each parser exposes a handle(line, timestamp, line_counter) method that
returns an event dataclass on a match, or None if the line doesn't apply.

Mirrors the Services/Parsing/*.cs parsers and Services/Handlers/TriggerHandler.cs.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import List, Optional

from eq_spells import EQSpells, SPACE_YOU
from models import (
    Spell,
    SpellCastOnOtherEvent,
    SpellType,
    SpellWornOffOtherEvent,
    SpellWornOffSelfEvent,
    TriggerMatchEvent,
    YouBeginCastingEvent,
    YouFinishCastingEvent,
)
from spell_durations import match_closest_level_to_spell
from trigger import Trigger

# ---------------------------------------------------------------------------
# Helpers shared across parsers
# ---------------------------------------------------------------------------

_IGNORE_SPELL_GUESSES = {"Tigir's Insects"}
_IGNORE_CAST_OTHER_TYPES = {
    SpellType.TargetedAreaofEffect,
}

_WORN_OFF_OTHER_RE = re.compile(
    r"^Your (?P<spell_name>[\w ]+) spell has worn off\.",
    re.IGNORECASE,
)

YOU_BEGIN_CASTING = "You begin casting "


# ---------------------------------------------------------------------------
# YouBeginCastingParser
# ---------------------------------------------------------------------------

class YouBeginCastingParser:
    """
    Detects 'You begin casting <SpellName>.' and resolves the spell.

    Mirrors YouBeginCastingParser.cs.
    """

    def __init__(
        self,
        eq_spells: EQSpells,
        player_class=None,
        player_level: Optional[int] = None,
    ) -> None:
        self.eq_spells = eq_spells
        self.player_class = player_class
        self.player_level = player_level
        # Updated externally when the player begins a cast
        self.current_casting_spell: Optional[Spell] = None
        self.cast_started_at: Optional[datetime] = None

    def handle(
        self, line: str, timestamp: datetime, line_counter: int
    ) -> Optional[YouBeginCastingEvent]:
        if not line.startswith(YOU_BEGIN_CASTING):
            return None

        spell_name = line[len(YOU_BEGIN_CASTING):].strip().rstrip(".")
        candidates = self.eq_spells.you_cast.get(spell_name)
        if not candidates:
            return None

        spell = match_closest_level_to_spell(candidates, self.player_class, self.player_level)
        if spell is None:
            return None

        self.current_casting_spell = spell
        self.cast_started_at = timestamp

        return YouBeginCastingEvent(
            timestamp=timestamp,
            line=line,
            line_counter=line_counter,
            spell=spell,
        )


# ---------------------------------------------------------------------------
# YouFinishCastingParser
# ---------------------------------------------------------------------------

class YouFinishCastingParser:
    """
    Confirms a spell landed after 'You begin casting'.

    Two match paths (mirrors YouFinishCasting_SpellCastOnYou_Parser.cs):
      1. line == spell.cast_on_you          → cast on yourself
      2. line.endswith(spell.cast_on_other) → cast on a target
    Also handles the 'protected' message and the Theft of Thought edge case.

    Mirrors YouFinishCasting_SpellCastOnYou_Parser.cs.
    """

    # Tolerate up to 600 ms before the cast_time expires
    _EARLY_TOLERANCE_MS = 600

    def __init__(
        self,
        eq_spells: EQSpells,
        begin_casting_parser: YouBeginCastingParser,
        player_class=None,
        player_level: Optional[int] = None,
    ) -> None:
        self.eq_spells = eq_spells
        self.begin = begin_casting_parser
        self.player_class = player_class
        self.player_level = player_level

    def handle(
        self, line: str, timestamp: datetime, line_counter: int
    ) -> Optional[YouFinishCastingEvent]:
        spell = self.begin.current_casting_spell
        started = self.begin.cast_started_at

        if spell and started:
            elapsed_ms = (timestamp - started).total_seconds() * 1000
            if elapsed_ms >= spell.cast_time - self._EARLY_TOLERANCE_MS:
                event = self._try_match_active_cast(spell, line, timestamp, line_counter)
                if event:
                    self.begin.current_casting_spell = None
                    return event

        # strip trailing double-period (some messages have it)
        check = line[:-1] if line.endswith("..") else line

        candidates = self.eq_spells.cast_on_you.get(check)
        if candidates:
            candidates = [s for s in candidates if s.name not in _IGNORE_SPELL_GUESSES]
            spell = match_closest_level_to_spell(candidates, self.player_class, self.player_level)
            if spell:
                return YouFinishCastingEvent(
                    timestamp=timestamp,
                    line=line,
                    line_counter=line_counter,
                    spell=spell,
                    target_name=SPACE_YOU,
                )

        return None

    def _try_match_active_cast(
        self,
        spell: Spell,
        line: str,
        timestamp: datetime,
        line_counter: int,
    ) -> Optional[YouFinishCastingEvent]:
        # exact match → you cast it on yourself
        if line == spell.cast_on_you:
            return YouFinishCastingEvent(
                timestamp=timestamp,
                line=line,
                line_counter=line_counter,
                spell=spell,
                target_name=SPACE_YOU,
            )

        # suffix match → you cast it on a target
        if spell.cast_on_other and line.endswith(spell.cast_on_other):
            target = line[: -len(spell.cast_on_other)].strip()
            return YouFinishCastingEvent(
                timestamp=timestamp,
                line=line,
                line_counter=line_counter,
                spell=spell,
                target_name=target,
            )

        return None


# ---------------------------------------------------------------------------
# SpellWornOffSelfParser
# ---------------------------------------------------------------------------

class SpellWornOffSelfParser:
    """
    Detects spell-fades messages by exact dictionary lookup.

    Mirrors SpellWornOffSelfParser.cs.
    """

    def __init__(self, eq_spells: EQSpells) -> None:
        self.eq_spells = eq_spells

    def handle(
        self, line: str, timestamp: datetime, line_counter: int
    ) -> Optional[SpellWornOffSelfEvent]:
        spells = self.eq_spells.worn_off.get(line)
        if spells:
            return SpellWornOffSelfEvent(
                timestamp=timestamp,
                line=line,
                line_counter=line_counter,
                spell_names=[s.name for s in spells],
            )
        return None


# ---------------------------------------------------------------------------
# SpellWornOffOtherParser
# ---------------------------------------------------------------------------

class SpellWornOffOtherParser:
    """
    Detects 'Your <spell_name> spell has worn off.'

    Mirrors SpellWornOffOtherParser.cs.
    """

    def handle(
        self, line: str, timestamp: datetime, line_counter: int
    ) -> Optional[SpellWornOffOtherEvent]:
        m = _WORN_OFF_OTHER_RE.match(line)
        if m:
            return SpellWornOffOtherEvent(
                timestamp=timestamp,
                line=line,
                line_counter=line_counter,
                spell_name=m.group("spell_name"),
            )
        return None


# ---------------------------------------------------------------------------
# SpellCastOnOtherParser
# ---------------------------------------------------------------------------

class SpellCastOnOtherParser:
    """
    Detects spells landing on other players/NPCs.

    Strategy (mirrors SpellCastOnOtherParser.cs):
      1. Skip lines that start with "Your " (those belong to worn-off parsers).
      2. Try an apostrophe split — many mob names contain 's (e.g. "a rabbit's fur ignites").
      3. Fall back to the active cast (if the user was casting something).
      4. Brute-force: strip 1–5 leading words as the target name and check the remainder.
    """

    _MAX_TARGET_WORDS = 5

    def __init__(
        self,
        eq_spells: EQSpells,
        begin_casting_parser: YouBeginCastingParser,
        player_class=None,
        player_level: Optional[int] = None,
    ) -> None:
        self.eq_spells = eq_spells
        self.begin = begin_casting_parser
        self.player_class = player_class
        self.player_level = player_level

    def handle(
        self, line: str, timestamp: datetime, line_counter: int
    ) -> Optional[SpellCastOnOtherEvent]:
        if line.startswith("Your "):
            return None

        # --- apostrophe split ---
        apos_idx = line.find("'")
        if apos_idx != -1:
            spell_msg = line[apos_idx:].strip()
            event = self._lookup_cast_other(spell_msg, line, timestamp, line_counter)
            if event:
                return event

        # --- active cast fallback ---
        spell = self.begin.current_casting_spell
        started = self.begin.cast_started_at
        if spell and started:
            if line == spell.cast_on_you:
                return SpellCastOnOtherEvent(
                    timestamp=timestamp,
                    line=line,
                    line_counter=line_counter,
                    spells=[spell],
                    target_name=SPACE_YOU,
                )
            if spell.cast_on_other and line.endswith(spell.cast_on_other):
                target = line[: -len(spell.cast_on_other)].strip()
                return SpellCastOnOtherEvent(
                    timestamp=timestamp,
                    line=line,
                    line_counter=line_counter,
                    spells=[spell],
                    target_name=target,
                )

        # --- brute-force word-split ---
        pos = 0
        for _ in range(self._MAX_TARGET_WORDS):
            pos = line.find(" ", pos + 1)
            if pos == -1 or pos >= len(line):
                break
            target_name = line[:pos].strip()
            spell_msg = line[pos:].strip()
            event = self._lookup_cast_other(
                spell_msg, line, timestamp, line_counter, target_override=target_name
            )
            if event:
                return event

        return None

    def _lookup_cast_other(
        self,
        spell_msg: str,
        full_line: str,
        timestamp: datetime,
        line_counter: int,
        target_override: Optional[str] = None,
    ) -> Optional[SpellCastOnOtherEvent]:
        candidates = self.eq_spells.cast_on_other.get(spell_msg)
        if not candidates:
            return None

        candidates = [
            s for s in candidates
            if s.name not in _IGNORE_SPELL_GUESSES
            and (s.spell_type not in _IGNORE_CAST_OTHER_TYPES
                 or s.name.lower() == "wake of tranquility")
        ]
        if not candidates:
            return None

        if target_override is not None:
            target = target_override
        else:
            first = candidates[0]
            target = full_line.replace(first.cast_on_other, "").strip() if first.cast_on_other else ""

        return SpellCastOnOtherEvent(
            timestamp=timestamp,
            line=full_line,
            line_counter=line_counter,
            spells=candidates,
            target_name=target,
        )


# ---------------------------------------------------------------------------
# TriggerHandler
# ---------------------------------------------------------------------------

class TriggerHandler:
    """
    Matches each log line against user-defined triggers.

    Mirrors TriggerHandler.cs / Services/Handlers/TriggerHandler.cs.
    """

    def __init__(self, triggers: List[Trigger]) -> None:
        self.triggers = triggers

    def handle(
        self, line: str, timestamp: datetime, line_counter: int
    ) -> List[TriggerMatchEvent]:
        events: List[TriggerMatchEvent] = []
        for trigger in self.triggers:
            if not trigger.trigger_enabled:
                continue
            if trigger.match(line):
                events.append(
                    TriggerMatchEvent(
                        timestamp=timestamp,
                        line=line,
                        line_counter=line_counter,
                        trigger_name=trigger.trigger_name,
                        display_text=trigger.expanded_display_text if trigger.display_text_enabled else None,
                        audio_text=trigger.expanded_audio_text if trigger.audio_text_enabled else None,
                    )
                )
        return events
