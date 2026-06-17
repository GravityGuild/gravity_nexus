"""TimerCategory — folder node for the timer trigger tree."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Union


@dataclass
class TimerCategory:
    """A named folder that can hold timers or nested sub-categories."""

    name: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    expanded: bool = True
    children: list = field(default_factory=list)  # list[TimerCategory | TimerDefinition]

    def to_dict(self) -> dict:
        return {
            "type": "category",
            "id": self.id,
            "name": self.name,
            "expanded": self.expanded,
            "children": [c.to_dict() for c in self.children],
        }

    @staticmethod
    def from_dict(d: dict) -> "TimerCategory":
        from models.timer_model import TimerDefinition

        children: list[Union[TimerCategory, TimerDefinition]] = []
        for child in d.get("children", []):
            if child.get("type") == "category":
                children.append(TimerCategory.from_dict(child))
            else:
                children.append(TimerDefinition.from_dict(child))
        return TimerCategory(
            name=d["name"],
            id=d.get("id", str(uuid.uuid4())),
            expanded=d.get("expanded", True),
            children=children,
        )
