"""Timer data model — represents a single countdown timer."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum, auto


class TimerState(Enum):
    RUNNING = auto()
    EXPIRED = auto()


@dataclass
class TimerColorPreset:
    """Named bar/background color pair reusable across timers."""

    name: str
    bar_color: str = ""   # hex or empty = theme accent
    bg_color: str = ""    # hex or empty = theme default

    def to_dict(self) -> dict:
        return {"name": self.name, "bar_color": self.bar_color, "bg_color": self.bg_color}

    @staticmethod
    def from_dict(d: dict) -> "TimerColorPreset":
        return TimerColorPreset(
            name=d["name"],
            bar_color=d.get("bar_color", ""),
            bg_color=d.get("bg_color", ""),
        )


@dataclass
class TimerData:
    """Mutable countdown timer state."""

    name: str
    duration_secs: int
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    elapsed_secs: float = 0.0
    state: TimerState = TimerState.RUNNING
    bar_color: str = ""   # hex e.g. "#57C7FF", empty = theme default
    bg_color: str = ""    # hex e.g. "#0B1730", empty = theme default

    @property
    def progress(self) -> float:
        """Elapsed fraction in [0.0, 1.0]."""
        if self.duration_secs <= 0:
            return 1.0
        return min(1.0, self.elapsed_secs / self.duration_secs)

    @property
    def remaining_secs(self) -> float:
        return max(0.0, float(self.duration_secs) - self.elapsed_secs)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "duration_secs": self.duration_secs,
            "elapsed_secs": self.elapsed_secs,
            "state": self.state.name,
            "bar_color": self.bar_color,
            "bg_color": self.bg_color,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "TimerData":
        return cls(
            name=d["name"],
            duration_secs=d["duration_secs"],
            id=d["id"],
            elapsed_secs=d["elapsed_secs"],
            state=TimerState[d["state"]],
            bar_color=d.get("bar_color", ""),
            bg_color=d.get("bg_color", ""),
        )


@dataclass
class TimerDefinition:
    """Persisted user-defined timer configuration."""

    name: str
    duration_secs: int
    enabled: bool = True
    preset_name: str = "Default"
    trigger_name: str = ""
    search_text: str = ""
    use_regex: bool = False

    def to_dict(self) -> dict:
        return {
            "type": "timer",
            "name": self.name,
            "duration_secs": self.duration_secs,
            "enabled": self.enabled,
            "preset_name": self.preset_name,
            "trigger_name": self.trigger_name,
            "search_text": self.search_text,
            "use_regex": self.use_regex,
        }

    @staticmethod
    def from_dict(d: dict) -> "TimerDefinition":
        return TimerDefinition(
            name=d["name"],
            duration_secs=int(d["duration_secs"]),
            enabled=bool(d.get("enabled", True)),
            preset_name=d.get("preset_name", "Default"),
            trigger_name=d.get("trigger_name", ""),
            search_text=d.get("search_text", ""),
            use_regex=bool(d.get("use_regex", False)),
        )
