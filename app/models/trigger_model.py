"""Trigger model — dataclasses for the trigger editor."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Literal, List


OperatorType = Literal["AND", "OR", "NOT", "WITHIN"]
EventType = Literal["spell_wears_off", "spell_cast", "spell_resisted",
                    "item_linked", "tell_received", "text_match"]
ConditionType = Literal["context", "trigger_fired", "within"]


@dataclass
class PrimaryEvent:
    event_type: EventType = "spell_wears_off"
    spell_name: str = ""
    target: str = "current_target"
    text_pattern: str = ""
    use_regex: bool = False

    def to_dict(self) -> dict:
        return {
            "event_type": self.event_type,
            "spell_name": self.spell_name,
            "target": self.target,
            "text_pattern": self.text_pattern,
            "use_regex": self.use_regex,
        }

    @staticmethod
    def from_dict(d: dict) -> "PrimaryEvent":
        return PrimaryEvent(
            event_type=d.get("event_type", "spell_wears_off"),
            spell_name=d.get("spell_name", ""),
            target=d.get("target", "current_target"),
            text_pattern=d.get("text_pattern", ""),
            use_regex=d.get("use_regex", False),
        )


@dataclass
class ConditionRow:
    operator: OperatorType = "AND"
    condition_type: ConditionType = "context"
    context_value: str = "inCombat"
    trigger_name: str = ""
    within_seconds: int = 5

    def to_dict(self) -> dict:
        return {
            "operator": self.operator,
            "condition_type": self.condition_type,
            "context_value": self.context_value,
            "trigger_name": self.trigger_name,
            "within_seconds": self.within_seconds,
        }

    @staticmethod
    def from_dict(d: dict) -> "ConditionRow":
        return ConditionRow(
            operator=d.get("operator", "AND"),
            condition_type=d.get("condition_type", "context"),
            context_value=d.get("context_value", "inCombat"),
            trigger_name=d.get("trigger_name", ""),
            within_seconds=d.get("within_seconds", 5),
        )


@dataclass
class SoundAction:
    type: str = "sound"
    file_path: str = ""
    volume: int = 80

    def to_dict(self) -> dict:
        return {"type": self.type, "file_path": self.file_path, "volume": self.volume}

    @staticmethod
    def from_dict(d: dict) -> "SoundAction":
        return SoundAction(file_path=d.get("file_path", ""), volume=d.get("volume", 80))


@dataclass
class MessageAction:
    type: str = "message"
    text: str = ""
    duration_seconds: int = 5
    color: str = "#FFFFFF"
    position: str = "top_center"

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "text": self.text,
            "duration_seconds": self.duration_seconds,
            "color": self.color,
            "position": self.position,
        }

    @staticmethod
    def from_dict(d: dict) -> "MessageAction":
        return MessageAction(
            text=d.get("text", ""),
            duration_seconds=d.get("duration_seconds", 5),
            color=d.get("color", "#FFFFFF"),
            position=d.get("position", "top_center"),
        )


@dataclass
class TimerAction:
    type: str = "timer"
    label: str = ""
    duration_seconds: int = 30
    warn_at_seconds: int = 5
    on_refire: Literal["restart", "ignore", "stack"] = "restart"
    end_condition: Literal["mob_killed", "trigger_fires", "never"] = "mob_killed"
    end_trigger_name: str = ""
    on_end_actions: List = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "label": self.label,
            "duration_seconds": self.duration_seconds,
            "warn_at_seconds": self.warn_at_seconds,
            "on_refire": self.on_refire,
            "end_condition": self.end_condition,
            "end_trigger_name": self.end_trigger_name,
            "on_end_actions": [a.to_dict() for a in self.on_end_actions],
        }

    @staticmethod
    def from_dict(d: dict) -> "TimerAction":
        return TimerAction(
            label=d.get("label", ""),
            duration_seconds=d.get("duration_seconds", 30),
            warn_at_seconds=d.get("warn_at_seconds", 5),
            on_refire=d.get("on_refire", "restart"),
            end_condition=d.get("end_condition", "mob_killed"),
            end_trigger_name=d.get("end_trigger_name", ""),
            on_end_actions=[_action_from_dict(a) for a in d.get("on_end_actions", [])],
        )


ActionType = SoundAction | MessageAction | TimerAction


def _action_from_dict(d: dict) -> ActionType:
    t = d.get("type", "sound")
    if t == "message":
        return MessageAction.from_dict(d)
    if t == "timer":
        return TimerAction.from_dict(d)
    return SoundAction.from_dict(d)


@dataclass
class Trigger:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    category: str = ""
    enabled: bool = True
    cooldown_seconds: int = 0
    condition_mode: Literal["simple", "advanced"] = "simple"
    primary_event: PrimaryEvent = field(default_factory=PrimaryEvent)
    condition_rows: List[ConditionRow] = field(default_factory=list)
    expression: str = ""
    actions: List[ActionType] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "enabled": self.enabled,
            "cooldown_seconds": self.cooldown_seconds,
            "condition_mode": self.condition_mode,
            "primary_event": self.primary_event.to_dict(),
            "condition_rows": [r.to_dict() for r in self.condition_rows],
            "expression": self.expression,
            "actions": [a.to_dict() for a in self.actions],
        }

    @staticmethod
    def from_dict(d: dict) -> "Trigger":
        return Trigger(
            id=d.get("id", str(uuid.uuid4())),
            name=d.get("name", ""),
            category=d.get("category", ""),
            enabled=d.get("enabled", True),
            cooldown_seconds=d.get("cooldown_seconds", 0),
            condition_mode=d.get("condition_mode", "simple"),
            primary_event=PrimaryEvent.from_dict(d.get("primary_event", {})),
            condition_rows=[ConditionRow.from_dict(r) for r in d.get("condition_rows", [])],
            expression=d.get("expression", ""),
            actions=[_action_from_dict(a) for a in d.get("actions", [])],
        )
